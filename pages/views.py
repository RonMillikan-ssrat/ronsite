from django.http import Http404
from django.shortcuts import render

from .models import Block, Page


def _render_page(request, page):
    blocks = list(page.blocks.all())
    columns = [
        (Block.LEFT, [b for b in blocks if b.column == Block.LEFT]),
        (Block.CENTER, [b for b in blocks if b.column == Block.CENTER]),
        (Block.RIGHT, [b for b in blocks if b.column == Block.RIGHT]),
    ]
    return render(request, "pages/page.html", {"page": page, "columns": columns})


def home(request):
    try:
        page = Page.objects.get(slug="home")
    except Page.DoesNotExist:
        raise Http404("Create a Page with slug 'home' (admin or fixture).")
    return _render_page(request, page)


def page_detail(request, slug):
    if slug == "home":
        raise Http404()  # home lives at "/"
    try:
        page = Page.objects.get(slug=slug)
    except Page.DoesNotExist:
        raise Http404()
    return _render_page(request, page)


def not_found(request, exception=None):
    return render(request, "pages/404.html", status=404)
