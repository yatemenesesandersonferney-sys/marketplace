from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def cop(valor):
    try:
        numero = Decimal(str(valor)).quantize(Decimal("1"))
    except (InvalidOperation, TypeError, ValueError):
        return "$0"
    formateado = f"{numero:,.0f}".replace(",", ".")
    return f"${formateado}"
