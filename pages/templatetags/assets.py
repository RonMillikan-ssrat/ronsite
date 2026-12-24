import hashlib
from pathlib import Path

from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()


@register.simple_tag
def asset(path):
    """Like {% static %}, plus a hash of the file's content: /static/...site.css?v=1a2b3c4d5e.

    Browsers keep static files for a while. The address changes when the file does, so a
    new page is never shown with an old stylesheet, script or image.
    """
    found = finders.find(path)
    if not found:
        raise ValueError(f"Static file not found: {path}")
    return f"{static(path)}?v={hashlib.sha256(Path(found).read_bytes()).hexdigest()[:10]}"
