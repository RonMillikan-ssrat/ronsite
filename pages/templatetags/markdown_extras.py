import markdown as md
from django import template
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def markdownify(text):
    """Render Markdown to HTML. Content comes from your own admin/fixture, so it is trusted."""
    return mark_safe(md.markdown(text or "", extensions=["extra", "sane_lists"]))
