from django import template

register = template.Library()


@register.filter
def clp(valor):
    """Formatea un monto en pesos chilenos con punto de miles: 4990 -> 4.990."""
    try:
        return f'{int(valor):,}'.replace(',', '.')
    except (TypeError, ValueError):
        return valor
