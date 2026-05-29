import json

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.http import HttpResponse
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth, TruncWeek, TruncYear
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CustomerForm, OrderForm, SignUpForm
from .models import Customer, Order, ShirtKameez, ShalwarTrouser, Coat, Pant, WaistCoat


def _simple_pdf_bytes(lines):
    def _escape(text):
        return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    # Use straightforward text operators to avoid malformed PDFs.
    content_lines = ["BT", "/F1 11 Tf", "14 TL", "72 790 Td"]
    for idx, line in enumerate(lines):
        if idx > 0:
            content_lines.append("T*")
        content_lines.append(f"({_escape(str(line))}) Tj")
    content_lines.append("ET")
    stream_text = "\n".join(content_lines)
    stream_bytes = stream_text.encode("latin-1", errors="replace")

    objects = []
    objects.append(b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n")
    objects.append(b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n")
    objects.append(
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n"
    )
    objects.append(b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n")
    objects.append(
        f"5 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("latin-1")
        + stream_bytes
        + b"\nendstream endobj\n"
    )

    pdf = b"%PDF-1.4\n"
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf += obj
    xref_offset = len(pdf)
    pdf += f"xref\n0 {len(offsets)}\n".encode("latin-1")
    pdf += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        pdf += f"{off:010d} 00000 n \n".encode("latin-1")
    pdf += (
        f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF".encode(
            "latin-1"
        )
    )
    return pdf


def signup_view(request):
    if request.user.is_authenticated and not request.user.is_superuser and User.objects.exists():
        messages.warning(request, "Only admin users can create new user accounts.")
        return redirect("dashboard")

    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            if not User.objects.exists():
                user.is_superuser = True
                user.is_staff = True
                user.save()
                login(request, user)
                messages.success(request, "Admin account created successfully. You are now logged in.")
                return redirect("dashboard")

            if not request.user.is_superuser:
                messages.error(request, "Only admin users can create new user accounts.")
                return redirect("login")

            role = form.cleaned_data.get("role")
            if role == "admin":
                user.is_superuser = True
                user.is_staff = True
            else:
                user.is_superuser = False
                user.is_staff = True
            user.save()
            messages.success(request, f"{role.capitalize()} account created successfully.")
            return redirect("dashboard")
    else:
        if User.objects.exists() and not request.user.is_superuser:
            messages.warning(request, "Please log in as admin to create new accounts.")
            return redirect("login")
        form = SignUpForm()

    return render(
        request,
        "management/signup.html",
        {
            "form": form,
            "show_role": not User.objects.exists() or request.user.is_superuser,
            "first_user": not User.objects.exists(),
        },
    )


def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def dashboard(request):
    status_counts = {
        "pending": Order.objects.filter(status="pending").count(),
        "in_progress": Order.objects.filter(status="in_progress").count(),
        "completed": Order.objects.filter(status="completed").count(),
        "delivered": Order.objects.filter(status="delivered").count(),
    }
    context = {
        "total_orders": Order.objects.count(),
        "pending_orders": status_counts["pending"],
        "completed_orders": status_counts["completed"],
        "revenue_summary": Order.objects.aggregate(total=Sum("paid_amount"))["total"] or 0,
        "status_labels_json": json.dumps(["Pending", "In Progress", "Completed", "Delivered"]),
        "status_data_json": json.dumps(
            [
                status_counts["pending"],
                status_counts["in_progress"],
                status_counts["completed"],
                status_counts["delivered"],
            ]
        ),
    }
    return render(request, "management/dashboard.html", context)


@login_required
def customer_list(request):
    q = request.GET.get("q", "").strip()
    customers = Customer.objects.all()
    if q:
        customers = customers.filter(Q(name__istartswith=q) | Q(phone__icontains=q))
    return render(request, "management/customer_list.html", {"customers": customers, "q": q})


@login_required
def customer_add(request):
    if request.method == "POST":
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save()
            return redirect("customer_detail", pk=customer.pk)
    else:
        form = CustomerForm()
    return render(request, "management/customer_form.html", {"form": form, "title": "Add Customer"})


@login_required
def customer_edit(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, "Customer updated successfully.")
            return redirect("customer_detail", pk=customer.pk)
    else:
        form = CustomerForm(instance=customer)
    return render(request, "management/customer_form.html", {"form": form, "title": "Edit Customer"})


@login_required
def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        customer.delete()
        messages.success(request, "Customer deleted successfully.")
        return redirect("customer_list")
    return redirect("customer_detail", pk=pk)


@login_required
def customer_detail(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    return render(request, "management/customer_detail.html", {"customer": customer, "orders": customer.orders.all()})


@login_required
def order_list(request):
    return render(request, "management/order_list.html", {"orders": Order.objects.select_related("customer").all()})


def _save_order_measurements(order, form):
    category = form.cleaned_data["category"]
    if category != "shalwar_kameez":
        ShirtKameez.objects.filter(order=order).delete()
        ShalwarTrouser.objects.filter(order=order).delete()
    if category != "pant_coat":
        Coat.objects.filter(order=order).delete()
        Pant.objects.filter(order=order).delete()
    if category != "dulha_dress":
        WaistCoat.objects.filter(order=order).delete()

    if category == "shalwar_kameez":
        ShirtKameez.objects.update_or_create(
            order=order,
            defaults={
                "length": form.cleaned_data["sk_length"],
                "sleeves": form.cleaned_data["sk_sleeves"],
                "shoulder": form.cleaned_data["sk_shoulder"],
                "chest": form.cleaned_data["sk_chest"],
                "waist": form.cleaned_data["sk_waist"],
                "hip": form.cleaned_data["sk_hip"],
                "collar": form.cleaned_data["sk_collar"],
                "cuff": form.cleaned_data["sk_cuff"],
                "front_plate": form.cleaned_data["sk_front_plate"],
                "stitching": form.cleaned_data["sk_stitching"],
                "collar_style": form.cleaned_data["sk_collar_style"],
                "bottom_hem": form.cleaned_data["sk_bottom_hem"],
                "front_pocket": form.cleaned_data["sk_front_pocket"],
                "side_pocket": form.cleaned_data["sk_side_pocket"],
                "cuff_style": form.cleaned_data["sk_cuff_style"],
                "front_plate_style": form.cleaned_data["sk_front_plate_style"],
                "buttons": form.cleaned_data["sk_buttons"],
                "comment": form.cleaned_data["sk_comment"],
            },
        )
        ShalwarTrouser.objects.update_or_create(
            order=order,
            defaults={
                "length": form.cleaned_data["st_length"],
                "bottom_size": form.cleaned_data["st_bottom_size"],
                "bottom_style": form.cleaned_data["st_bottom_style"],
                "thigh": form.cleaned_data["st_thigh"],
                "hip": form.cleaned_data["st_hip"],
                "pocket": form.cleaned_data["st_pocket"],
            },
        )
    elif category == "pant_coat":
        Coat.objects.update_or_create(
            order=order,
            defaults={
                "length": form.cleaned_data["coat_length"],
                "shoulder": form.cleaned_data["coat_shoulder"],
                "sleeves": form.cleaned_data["coat_sleeves"],
                "chest": form.cleaned_data["coat_chest"],
                "waist": form.cleaned_data["coat_waist"],
                "hip": form.cleaned_data["coat_hip"],
                "collar": form.cleaned_data["coat_collar"],
                "coat_style": form.cleaned_data["coat_style"],
                "lapel_style": form.cleaned_data["coat_lapel_style"],
                "coat_vent": form.cleaned_data["coat_vent"],
                "front_buttons": form.cleaned_data["coat_front_buttons"],
                "comment": form.cleaned_data["coat_comment"],
            },
        )
        Pant.objects.update_or_create(
            order=order,
            defaults={
                "length": form.cleaned_data["pant_length"],
                "waist": form.cleaned_data["pant_waist"],
                "hip": form.cleaned_data["pant_hip"],
                "thigh": form.cleaned_data["pant_thigh"],
                "bottom": form.cleaned_data["pant_bottom"],
                "fly": form.cleaned_data["pant_fly"],
            },
        )
    elif category == "dulha_dress":
        WaistCoat.objects.update_or_create(
            order=order,
            defaults={
                "length": form.cleaned_data["wc_length"],
                "shoulder": form.cleaned_data["wc_shoulder"],
                "chest": form.cleaned_data["wc_chest"],
                "waist": form.cleaned_data["wc_waist"],
                "hip": form.cleaned_data["wc_hip"],
                "collar": form.cleaned_data["wc_collar"],
                "lapel_style": form.cleaned_data["wc_lapel_style"],
                "coat_vent": form.cleaned_data["wc_coat_vent"],
                "comment": form.cleaned_data["wc_comment"],
            },
        )


@login_required
def order_add(request):
    if request.method == "POST":
        form = OrderForm(request.POST)
        if not request.user.is_superuser:
            form.fields.pop("paid_amount", None)
            form.fields.pop("payment_method", None)
        if form.is_valid():
            order = form.save()
            _save_order_measurements(order, form)
            messages.success(request, "Order created successfully.")
            return redirect("order_detail", pk=order.pk)
    else:
        form = OrderForm()
        if not request.user.is_superuser:
            form.fields.pop("paid_amount", None)
            form.fields.pop("payment_method", None)
    return render(request, "management/order_form.html", {"form": form, "title": "Create Order"})


@login_required
def order_edit(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == "POST":
        form = OrderForm(request.POST, instance=order)
        if form.is_valid():
            order = form.save()
            _save_order_measurements(order, form)
            messages.success(request, "Order updated successfully.")
            return redirect("order_detail", pk=order.pk)
    else:
        initial = {}
        try:
            sk = order.shirt_kameez
            initial.update({
                "sk_length": sk.length,
                "sk_sleeves": sk.sleeves,
                "sk_shoulder": sk.shoulder,
                "sk_chest": sk.chest,
                "sk_waist": sk.waist,
                "sk_hip": sk.hip,
                "sk_collar": sk.collar,
                "sk_cuff": sk.cuff,
                "sk_front_plate": sk.front_plate,
                "sk_stitching": sk.stitching,
                "sk_collar_style": sk.collar_style,
                "sk_bottom_hem": sk.bottom_hem,
                "sk_front_pocket": sk.front_pocket,
                "sk_side_pocket": sk.side_pocket,
                "sk_cuff_style": sk.cuff_style,
                "sk_front_plate_style": sk.front_plate_style,
                "sk_buttons": sk.buttons,
                "sk_comment": sk.comment,
            })
        except ShirtKameez.DoesNotExist:
            pass
        try:
            st = order.shalwar_trouser
            initial.update({
                "st_length": st.length,
                "st_bottom_size": st.bottom_size,
                "st_bottom_style": st.bottom_style,
                "st_thigh": st.thigh,
                "st_hip": st.hip,
                "st_pocket": st.pocket,
            })
        except ShalwarTrouser.DoesNotExist:
            pass
        try:
            coat = order.coat
            initial.update({
                "coat_length": coat.length,
                "coat_shoulder": coat.shoulder,
                "coat_sleeves": coat.sleeves,
                "coat_chest": coat.chest,
                "coat_waist": coat.waist,
                "coat_hip": coat.hip,
                "coat_collar": coat.collar,
                "coat_style": coat.coat_style,
                "coat_lapel_style": coat.lapel_style,
                "coat_vent": coat.coat_vent,
                "coat_front_buttons": coat.front_buttons,
                "coat_comment": coat.comment,
            })
        except Coat.DoesNotExist:
            pass
        try:
            pant = order.pant
            initial.update({
                "pant_length": pant.length,
                "pant_waist": pant.waist,
                "pant_hip": pant.hip,
                "pant_thigh": pant.thigh,
                "pant_bottom": pant.bottom,
                "pant_fly": pant.fly,
            })
        except Pant.DoesNotExist:
            pass
        try:
            wc = order.waistcoat
            initial.update({
                "wc_length": wc.length,
                "wc_shoulder": wc.shoulder,
                "wc_chest": wc.chest,
                "wc_waist": wc.waist,
                "wc_hip": wc.hip,
                "wc_collar": wc.collar,
                "wc_lapel_style": wc.lapel_style,
                "wc_coat_vent": wc.coat_vent,
                "wc_comment": wc.comment,
            })
        except WaistCoat.DoesNotExist:
            pass
        form = OrderForm(instance=order, initial=initial)
        if not request.user.is_superuser:
            form.fields.pop("paid_amount", None)
            form.fields.pop("payment_method", None)
    return render(request, "management/order_form.html", {"form": form, "title": "Edit Order"})


@login_required
def order_delete(request, pk):
    order = get_object_or_404(Order, pk=pk)
    if request.method == "POST":
        order.delete()
        messages.success(request, "Order deleted successfully.")
        return redirect("order_list")
    return redirect("order_detail", pk=pk)


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related("customer"), pk=pk)
    shirt_measurements = None
    shalwar_measurements = None
    coat_measurements = None
    pant_measurements = None
    waistcoat_measurements = None
    if order.category == "shalwar_kameez":
        shirt_measurements = getattr(order, "shirt_kameez", None)
        shalwar_measurements = getattr(order, "shalwar_trouser", None)
    elif order.category == "pant_coat":
        coat_measurements = getattr(order, "coat", None)
        pant_measurements = getattr(order, "pant", None)
    elif order.category == "dulha_dress":
        waistcoat_measurements = getattr(order, "waistcoat", None)
    return render(
        request,
        "management/order_detail.html",
        {
            "order": order,
            "shirt_measurements": shirt_measurements,
            "shalwar_measurements": shalwar_measurements,
            "coat_measurements": coat_measurements,
            "pant_measurements": pant_measurements,
            "waistcoat_measurements": waistcoat_measurements,
        },
    )


@login_required
def order_pdf_slip(request, pk):
    order = get_object_or_404(Order.objects.select_related("customer"), pk=pk)
    shirt_measurements = None
    shalwar_measurements = None
    coat_measurements = None
    pant_measurements = None
    waistcoat_measurements = None
    if order.category == "shalwar_kameez":
        shirt_measurements = getattr(order, "shirt_kameez", None)
        shalwar_measurements = getattr(order, "shalwar_trouser", None)
    elif order.category == "pant_coat":
        coat_measurements = getattr(order, "coat", None)
        pant_measurements = getattr(order, "pant", None)
    elif order.category == "dulha_dress":
        waistcoat_measurements = getattr(order, "waistcoat", None)

    lines = [
        "ABC Tailor Shop",
        "Address: ABC Address",
        "Mobile Number: 0300-1234567",
        "",
        "Tailor Order Slip",
        f"Order ID: {order.id}",
        "",
        f"Customer: {order.customer.name}",
        f"Phone: {order.customer.phone}",
        f"Category: {order.get_category_display()}",
        f"Status: {order.get_status_display()}",
        f"Order Date: {order.order_date}",
        f"Delivery Date: {order.delivery_date}",
        "",
        f"Total: {order.total_amount}",
    ]
    if request.user.is_superuser:
        lines.extend([
            f"Paid: {order.paid_amount}",
            f"Remaining: {order.remaining_amount}",
        ])
    lines.extend([
        "",
        "Measurements:",
    ])
    if order.category == "shalwar_kameez" and shirt_measurements and shalwar_measurements:
        lines.append("Shirt/Kameez Measurements:")
        for field_name, value in shirt_measurements.__dict__.items():
            if field_name.startswith("_") or field_name in {"id", "order_id"}:
                continue
            lines.append(f"{field_name.replace('_', ' ').title()}: {value}")
        lines.append("")
        lines.append("Shalwar/Trouser Measurements:")
        for field_name, value in shalwar_measurements.__dict__.items():
            if field_name.startswith("_") or field_name in {"id", "order_id"}:
                continue
            lines.append(f"{field_name.replace('_', ' ').title()}: {value}")
    elif order.category == "pant_coat" and coat_measurements and pant_measurements:
        lines.append("Coat Measurements:")
        lines.append(f"Length: {coat_measurements.length}")
        lines.append(f"Shoulder: {coat_measurements.shoulder}")
        lines.append(f"Sleeves: {coat_measurements.sleeves}")
        lines.append(f"Chest: {coat_measurements.chest}")
        lines.append(f"Waist/Stomach: {coat_measurements.waist}")
        lines.append(f"Hip: {coat_measurements.hip}")
        lines.append(f"Collar: {coat_measurements.collar}")
        lines.append(f"Coat Style: {coat_measurements.get_coat_style_display()}")
        lines.append(f"Lapel Style: {coat_measurements.get_lapel_style_display()}")
        lines.append(f"Coat Vent: {coat_measurements.get_coat_vent_display()}")
        lines.append(f"Front Buttons: {coat_measurements.get_front_buttons_display()}")
        lines.append(f"Comment: {coat_measurements.comment}")
        lines.append("")
        lines.append("Pant Measurements:")
        lines.append(f"Length: {pant_measurements.length}")
        lines.append(f"Waist: {pant_measurements.waist}")
        lines.append(f"Hip: {pant_measurements.hip}")
        lines.append(f"Thigh: {pant_measurements.thigh}")
        lines.append(f"Bottom: {pant_measurements.bottom}")
        lines.append(f"Fly: {pant_measurements.fly}")
    elif order.category == "dulha_dress" and waistcoat_measurements:
        lines.append("WaistCoat Measurements:")
        lines.append(f"Length: {waistcoat_measurements.length}")
        lines.append(f"Shoulder: {waistcoat_measurements.shoulder}")
        lines.append(f"Chest: {waistcoat_measurements.chest}")
        lines.append(f"Waist/Stomach: {waistcoat_measurements.waist}")
        lines.append(f"Hip: {waistcoat_measurements.hip}")
        lines.append(f"Collar: {waistcoat_measurements.get_collar_display()}")
        lines.append(f"Lapel Style: {waistcoat_measurements.get_lapel_style_display()}")
        lines.append(f"Coat Vent: {waistcoat_measurements.get_coat_vent_display()}")
        lines.append(f"Comment: {waistcoat_measurements.comment}")
    else:
        lines.append("No measurements available.")

    response = HttpResponse(_simple_pdf_bytes(lines), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="order-slip-{order.id}.pdf"'
    return response


@login_required
def order_measurement_slip(request, pk):
    order = get_object_or_404(Order.objects.select_related("customer"), pk=pk)
    shirt_measurements = None
    shalwar_measurements = None
    coat_measurements = None
    pant_measurements = None
    waistcoat_measurements = None
    if order.category == "shalwar_kameez":
        shirt_measurements = getattr(order, "shirt_kameez", None)
        shalwar_measurements = getattr(order, "shalwar_trouser", None)
    elif order.category == "pant_coat":
        coat_measurements = getattr(order, "coat", None)
        pant_measurements = getattr(order, "pant", None)
    elif order.category == "dulha_dress":
        waistcoat_measurements = getattr(order, "waistcoat", None)

    lines = [
        "ABC Tailor Shop",
        "Address: ABC Address",
        "Mobile Number: 0300-1234567",
        "",
        "Measurement Slip",
        f"Order ID: {order.id}",
        "",
        f"Customer: {order.customer.name}",
        f"Phone: {order.customer.phone}",
        f"Category: {order.get_category_display()}",
        "",
        "Measurements:",
    ]

    if order.category == "shalwar_kameez" and shirt_measurements and shalwar_measurements:
        lines.append("Shirt/Kameez Measurements:")
        for field_name, value in shirt_measurements.__dict__.items():
            if field_name.startswith("_") or field_name in {"id", "order_id"}:
                continue
            lines.append(f"{field_name.replace('_', ' ').title()}: {value}")
        lines.append("")
        lines.append("Shalwar/Trouser Measurements:")
        for field_name, value in shalwar_measurements.__dict__.items():
            if field_name.startswith("_") or field_name in {"id", "order_id"}:
                continue
            lines.append(f"{field_name.replace('_', ' ').title()}: {value}")
    elif order.category == "pant_coat" and coat_measurements and pant_measurements:
        lines.append("Coat Measurements:")
        lines.append(f"Length: {coat_measurements.length}")
        lines.append(f"Shoulder: {coat_measurements.shoulder}")
        lines.append(f"Sleeves: {coat_measurements.sleeves}")
        lines.append(f"Chest: {coat_measurements.chest}")
        lines.append(f"Waist/Stomach: {coat_measurements.waist}")
        lines.append(f"Hip: {coat_measurements.hip}")
        lines.append(f"Collar: {coat_measurements.collar}")
        lines.append(f"Coat Style: {coat_measurements.get_coat_style_display()}")
        lines.append(f"Lapel Style: {coat_measurements.get_lapel_style_display()}")
        lines.append(f"Coat Vent: {coat_measurements.get_coat_vent_display()}")
        lines.append(f"Front Buttons: {coat_measurements.get_front_buttons_display()}")
        lines.append(f"Comment: {coat_measurements.comment}")
        lines.append("")
        lines.append("Pant Measurements:")
        lines.append(f"Length: {pant_measurements.length}")
        lines.append(f"Waist: {pant_measurements.waist}")
        lines.append(f"Hip: {pant_measurements.hip}")
        lines.append(f"Thigh: {pant_measurements.thigh}")
        lines.append(f"Bottom: {pant_measurements.bottom}")
        lines.append(f"Fly: {pant_measurements.fly}")
    elif order.category == "dulha_dress" and waistcoat_measurements:
        lines.append("WaistCoat Measurements:")
        lines.append(f"Length: {waistcoat_measurements.length}")
        lines.append(f"Shoulder: {waistcoat_measurements.shoulder}")
        lines.append(f"Chest: {waistcoat_measurements.chest}")
        lines.append(f"Waist/Stomach: {waistcoat_measurements.waist}")
        lines.append(f"Hip: {waistcoat_measurements.hip}")
        lines.append(f"Collar: {waistcoat_measurements.get_collar_display()}")
        lines.append(f"Lapel Style: {waistcoat_measurements.get_lapel_style_display()}")
        lines.append(f"Coat Vent: {waistcoat_measurements.get_coat_vent_display()}")
        lines.append(f"Comment: {waistcoat_measurements.comment}")
    else:
        lines.append("No measurements available.")

    response = HttpResponse(_simple_pdf_bytes(lines), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="measurement-slip-{order.id}.pdf"'
    return response


@login_required
@user_passes_test(lambda u: u.is_superuser)
def payment_report(request):
    customer_id = request.GET.get("customer_id", "").strip()
    period = request.GET.get("period", "daily").strip().lower()

    customers = Customer.objects.order_by("name")
    orders = Order.objects.select_related("customer").all()

    if customer_id:
        orders = orders.filter(customer_id=customer_id)


    summary = orders.aggregate(
        received_total=Sum("paid_amount"),
        sales_total=Sum("total_amount"),
        order_count=Count("id"),
    )

    weekly_data = (
        orders.annotate(period=TruncWeek("delivery_date"))
        .values("period")
        .annotate(order_count=Count("id"), paid_total=Sum("paid_amount"), sales_total=Sum("total_amount"))
        .order_by("-period")
    )
    monthly_data = (
        orders.annotate(period=TruncMonth("delivery_date"))
        .values("period")
        .annotate(order_count=Count("id"), paid_total=Sum("paid_amount"), sales_total=Sum("total_amount"))
        .order_by("-period")
    )
    yearly_data = (
        orders.annotate(period=TruncYear("delivery_date"))
        .values("period")
        .annotate(order_count=Count("id"), paid_total=Sum("paid_amount"), sales_total=Sum("total_amount"))
        .order_by("-period")
    )

    daily_chart_data = (
        orders.values("delivery_date")
        .annotate(paid_total=Sum("paid_amount"), sales_total=Sum("total_amount"), order_count=Count("id"))
        .order_by("delivery_date")
    )

    if period == "weekly":
        progress_data = (
            orders.annotate(period=TruncWeek("delivery_date"))
            .values("period")
            .annotate(paid_total=Sum("paid_amount"))
            .order_by("period")
        )
        progress_labels = [row["period"].strftime("%Y-%m-%d") for row in progress_data]
    elif period == "monthly":
        progress_data = (
            orders.annotate(period=TruncMonth("delivery_date"))
            .values("period")
            .annotate(paid_total=Sum("paid_amount"))
            .order_by("period")
        )
        progress_labels = [row["period"].strftime("%Y-%m") for row in progress_data]
    elif period == "yearly":
        progress_data = (
            orders.annotate(period=TruncYear("delivery_date"))
            .values("period")
            .annotate(paid_total=Sum("paid_amount"))
            .order_by("period")
        )
        progress_labels = [row["period"].strftime("%Y") for row in progress_data]
    else:
        progress_data = (
            orders.values("delivery_date")
            .annotate(paid_total=Sum("paid_amount"))
            .order_by("delivery_date")
        )
        progress_labels = [row["delivery_date"].strftime("%Y-%m-%d") for row in progress_data]

    progress_amounts = [float(row["paid_total"] or 0) for row in progress_data]

    context = {
        "orders": orders.order_by("-order_date"),
        "customers": customers,
        "customer_id": customer_id,
        "period": period,
        "received_total": summary["received_total"] or 0,
        "sales_total": summary["sales_total"] or 0,
        "order_count": summary["order_count"] or 0,
        "weekly_data": weekly_data,
        "monthly_data": monthly_data,
        "yearly_data": yearly_data,
        "chart_labels_json": json.dumps([row["delivery_date"].strftime("%Y-%m-%d") for row in daily_chart_data]),
        "chart_paid_json": json.dumps([float(row["paid_total"] or 0) for row in daily_chart_data]),
        "chart_sales_json": json.dumps([float(row["sales_total"] or 0) for row in daily_chart_data]),
        "progress_labels_json": json.dumps(progress_labels),
        "progress_amount_json": json.dumps(progress_amounts),
    }
    return render(request, "management/payment_report.html", context)
