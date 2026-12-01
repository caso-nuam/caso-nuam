from django import template

from core.calculo import formato

register = template.Library()


@register.filter
def factor(valor):
    """Factor con 8 decimales y coma decimal (0,17400052)."""
    if valor is None or valor == "":
        return "—"
    return formato(valor)
