from datetime import date

from django.conf import settings

from .models import Page


def site(request):
    """Values available in every template: site name, nav pages, etc."""
    return {
        "SITE_NAME": settings.SITE_NAME,
        "SITE_TAGLINE": settings.SITE_TAGLINE,
        "GITHUB_URL": settings.GITHUB_URL,
        # Main address. Every copy of the site (e.g. the mirror domain) points search engines here.
        "SITE_URL": f"https://{settings.SITE_DOMAIN}",
        "nav_pages": Page.objects.filter(show_in_nav=True, parent=None),
        "current_year": date.today().year,
    }
