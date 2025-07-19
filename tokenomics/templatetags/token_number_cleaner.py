from django import template

register = template.Library()

@register.filter
def humanize_large_number_marketCap(value):
    if value is None:
        return "N/A"
    
    try:
        value = float(value)
    except (ValueError, TypeError):
        return value

    if value >= 1_000_000_000_000:
        return f'{value / 1_000_000_000_000:.2f}T'
    elif value >= 1_000_000_000:
        return f'{value / 1_000_000_000:.2f}B'
    elif value >= 1_000_000:
        return f'{value / 1_000_000:.2f}M'
    else:
        return f'{value:.2f}'

@register.filter
def format_percentage(value):
    if value is None:
        return "N/A"
    
    try:
        # Strip extra spaces and convert to float
        value = float(str(value).strip())
    except (ValueError, TypeError):
        return value
    return f'{value:.2f}%'

@register.filter
def format_price(value):
    if value is None:
        return "N/A"
    try:
        # Strip extra spaces and convert to float
        value = float(str(value).strip())
    except (ValueError, TypeError):
        return value
    return f'{value:,.2f}'

@register.filter
def format_volume(value):
    if value is None:
        return "N/A"
    
    try:
        # Strip extra spaces and convert to int
        value = int(str(value).strip())
    except (ValueError, TypeError):
        return value
    return f'{value:,}'
