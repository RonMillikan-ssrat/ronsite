from django import template

from pages import flood

register = template.Library()


@register.simple_tag
def flood_latest():
    """The newest flood run's pictures and captions, or None."""
    return flood.latest()
