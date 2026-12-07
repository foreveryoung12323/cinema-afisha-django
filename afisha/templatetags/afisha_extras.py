from django import template

register = template.Library()


@register.filter
def uah(value):
    try:
        return f"{int(value)} грн"
    except (ValueError, TypeError):
        return f"{value} грн"


@register.filter
def ukr_plural(number, forms):
    try:
        n = abs(int(number))
    except (ValueError, TypeError):
        return ""

    parts = [p.strip() for p in forms.split(",")]
    if len(parts) != 3:
        return ""

    if 11 <= (n % 100) <= 19:
        form = parts[2]
    elif n % 10 == 1:
        form = parts[0]
    elif 2 <= (n % 10) <= 4:
        form = parts[1]
    else:
        form = parts[2]

    return f"{number} {form}"