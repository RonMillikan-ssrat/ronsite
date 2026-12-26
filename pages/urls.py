"""
URLs are declared with distill_path instead of path. In dynamic mode they behave
exactly like django.urls.path. When you run `manage.py distill-local`, django-distill
calls each view once per item from distill_func and writes the HTML to disk.
"""
from django_distill import distill_path

from . import views
from .models import Page


def top_pages():
    for slug in Page.objects.filter(parent=None).exclude(slug="home").values_list("slug", flat=True):
        yield {"slug": slug}


def child_pages():
    for parent, slug in Page.objects.exclude(parent=None).values_list("parent__slug", "slug"):
        yield {"parent": parent, "slug": slug}


urlpatterns = [
    distill_path("", views.home, name="home", distill_file="index.html"),
    distill_path("<slug:slug>/", views.page_detail, name="page", distill_func=top_pages),
    distill_path("<slug:parent>/<slug:slug>/", views.page_detail, name="child_page", distill_func=child_pages),
    distill_path("projects/flood-mapping/progress/", views.flood_progress, name="flood_progress"),
    # Rendered so GitHub Pages can serve it for missing URLs.
    distill_path("404.html", views.not_found, name="not_found", distill_file="404.html",
                 distill_status_codes=[404]),
]
