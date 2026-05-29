from django import template
from django.utils.safestring import mark_safe

register = template.Library()

@register.filter(is_safe=True)
def highlight_prefix(value, query):
    if not query or not value:
        return value
    value_str = str(value)
    query_str = str(query)
    if value_str.lower().startswith(query_str.lower()):
        prefix = value_str[: len(query_str)]
        suffix = value_str[len(query_str) :]
        return mark_safe(f"<strong>{prefix}</strong>{suffix}")
    return value_str
