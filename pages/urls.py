"""
URLs are declared with distill_path instead of path. In dynamic mode they behave
exactly like django.urls.path. When you run `manage.py distill-local`, django-distill
calls each view once per item from distill_func and writes the HTML to disk.
"""
from django_distill import distill_path

from . import views
from .models import Page


def all_page_slugs():
    for slug in Page.objects.exclude(slug="home").values_list("slug", flat=True):
        yield {"slug": slug}


urlpatterns = [
    distill_path("", views.home, name="home", distill_file="index.html"),
    distill_path("<slug:slug>/", views.page_detail, name="page", distill_func=all_page_slugs),
    # Rendered so GitHub Pages can serve it for missing URLs.
    distill_path("404.html", views.not_found, name="not_found", distill_file="404.html",
                 distill_status_codes=[404]),
]
