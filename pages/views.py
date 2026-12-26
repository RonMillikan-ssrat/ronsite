from django.http import Http404
from django.shortcuts import get_object_or_404, render

from .models import Block, Page


def _render_page(request, page):
    blocks = list(page.blocks.all())
    columns = [
        (Block.LEFT, [b for b in blocks if b.column == Block.LEFT]),
        (Block.CENTER, [b for b in blocks if b.column == Block.CENTER]),
        (Block.RIGHT, [b for b in blocks if b.column == Block.RIGHT]),
    ]
    # Most pages fill all three columns. If one is empty, the others share the width.
    columns = [(name, column) for name, column in columns if column]
    children = page.children.select_related("parent")
    return render(request, "pages/page.html", {"page": page, "columns": columns, "children": children})


def home(request):
    try:
        page = Page.objects.get(slug="home")
    except Page.DoesNotExist:
        raise Http404("Create a Page with slug 'home' (admin or fixture).")
    return _render_page(request, page)


def page_detail(request, slug, parent=None):
    if slug == "home":
        raise Http404()  # home lives at "/"
    try:
        page = Page.objects.select_related("parent").get(slug=slug, parent__slug=parent)
    except Page.DoesNotExist:
        raise Http404()
    return _render_page(request, page)


def flood_progress(request):
    """How the flood project's model improved, linked from the flood page."""
    page = get_object_or_404(Page.objects.select_related("parent"), slug="flood-mapping")
    return render(request, "pages/flood_progress.html", {"page": page})


def not_found(request, exception=None):
    return render(request, "pages/404.html", status=404)
