import json

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth, TruncWeek, TruncYear
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CustomerForm, OrderForm, SignUpForm
from .models import Customer, DulhaDress, Order, PantCoat, ShalwarKameez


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
    if request.user.is_authenticated:
        return redirect("dashboard")
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Account created successfully.")
            return redirect("dashboard")
    else:
        form = SignUpForm()
    return render(request, "management/signup.html", {"form": form})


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
        customers = customers.filter(Q(name__icontains=q) | Q(phone__icontains=q))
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
        ShalwarKameez.objects.filter(order=order).delete()
    if category != "pant_coat":
        PantCoat.objects.filter(order=order).delete()
    if category != "dulha_dress":
        DulhaDress.objects.filter(order=order).delete()

    if category == "shalwar_kameez":
        ShalwarKameez.objects.update_or_create(
            order=order,
            defaults={
                "chest": form.cleaned_data["sk_chest"],
                "shoulder": form.cleaned_data["sk_shoulder"],
                "sleeve_length": form.cleaned_data["sk_sleeve_length"],
                "kameez_length": form.cleaned_data["sk_kameez_length"],
                "shalwar_length": form.cleaned_data["sk_shalwar_length"],
            },
        )
    elif category == "pant_coat":
        PantCoat.objects.update_or_create(
            order=order,
            defaults={
                "chest": form.cleaned_data["pc_chest"],
                "waist": form.cleaned_data["pc_waist"],
                "coat_length": form.cleaned_data["pc_coat_length"],
                "pant_length": form.cleaned_data["pc_pant_length"],
            },
        )
    elif category == "dulha_dress":
        DulhaDress.objects.update_or_create(
            order=order,
            defaults={
                "chest": form.cleaned_data["dd_chest"],
                "waist": form.cleaned_data["dd_waist"],
                "sherwani_length": form.cleaned_data["dd_sherwani_length"],
            },
        )


@login_required
def order_add(request):
    if request.method == "POST":
        form = OrderForm(request.POST)
        if form.is_valid():
            order = form.save()
            _save_order_measurements(order, form)
            messages.success(request, "Order created successfully.")
            return redirect("order_detail", pk=order.pk)
    else:
        form = OrderForm()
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
            sk = order.shalwar_kameez
            initial.update({
                "sk_chest": sk.chest,
                "sk_shoulder": sk.shoulder,
                "sk_sleeve_length": sk.sleeve_length,
                "sk_kameez_length": sk.kameez_length,
                "sk_shalwar_length": sk.shalwar_length,
            })
        except ShalwarKameez.DoesNotExist:
            pass
        try:
            pc = order.pant_coat
            initial.update({
                "pc_chest": pc.chest,
                "pc_waist": pc.waist,
                "pc_coat_length": pc.coat_length,
                "pc_pant_length": pc.pant_length,
            })
        except PantCoat.DoesNotExist:
            pass
        try:
            dd = order.dulha_dress
            initial.update({
                "dd_chest": dd.chest,
                "dd_waist": dd.waist,
                "dd_sherwani_length": dd.sherwani_length,
            })
        except DulhaDress.DoesNotExist:
            pass
        form = OrderForm(instance=order, initial=initial)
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
    measurements = None
    if order.category == "shalwar_kameez":
        measurements = getattr(order, "shalwar_kameez", None)
    elif order.category == "pant_coat":
        measurements = getattr(order, "pant_coat", None)
    elif order.category == "dulha_dress":
        measurements = getattr(order, "dulha_dress", None)
    return render(request, "management/order_detail.html", {"order": order, "measurements": measurements})


@login_required
def order_pdf_slip(request, pk):
    order = get_object_or_404(Order.objects.select_related("customer"), pk=pk)
    measurements = None
    if order.category == "shalwar_kameez":
        measurements = getattr(order, "shalwar_kameez", None)
    elif order.category == "pant_coat":
        measurements = getattr(order, "pant_coat", None)
    elif order.category == "dulha_dress":
        measurements = getattr(order, "dulha_dress", None)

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
        f"Paid: {order.paid_amount}",
        f"Remaining: {order.remaining_amount}",
        "",
        "Measurements:",
    ]
    if measurements:
        measurement_fields = []
        for field_name, value in measurements.__dict__.items():
            if field_name.startswith("_") or field_name in {"id", "order_id"}:
                continue
            measurement_fields.append(f"{field_name.replace('_', ' ').title()}: {value}")
        lines.append(" | ".join(measurement_fields))
    else:
        lines.append("No measurements available.")

    response = HttpResponse(_simple_pdf_bytes(lines), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="order-slip-{order.id}.pdf"'
    return response


@login_required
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
