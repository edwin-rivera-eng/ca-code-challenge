from django import template
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag
def stars(rating, show_value=True):
    """Mirror of WP theme's cr_stars() helper."""
    try:
        value = float(rating or 0)
    except (TypeError, ValueError):
        value = 0.0
    value = max(0.0, min(5.0, value))
    full = int(value)
    empty = 5 - full
    parts = ['<span class="stars" aria-label="Rating: {:.1f} out of 5">'.format(value)]
    parts.append('<span class="star-full">★</span>' * full)
    parts.append('<span class="star-empty">☆</span>' * empty)
    if show_value:
        parts.append(f'<span class="rating-value">{value:.1f}</span>')
    parts.append("</span>")
    return mark_safe("".join(parts))


@register.filter
def host_only(url: str) -> str:
    if not url:
        return ""
    return url.replace("https://", "").replace("http://", "").split("/")[0]
