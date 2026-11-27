from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def usd(valor):
    """Importe en USD con punto decimal y sin separador de miles.

    `floatformat` respeta el locale y con `LANGUAGE_CODE='es'` escribiría
    comas decimales; los precios del sitio se muestran siempre como $129.90.
    """
    try:
        return f"{Decimal(valor):.2f}"
    except (InvalidOperation, TypeError, ValueError):
        return "0.00"
