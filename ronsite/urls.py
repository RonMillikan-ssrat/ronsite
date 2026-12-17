from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),   # not exported to the static site
    path("", include("pages.urls")),
]

handler404 = "pages.views.not_found"
