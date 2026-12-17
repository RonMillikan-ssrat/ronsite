from django.test import TestCase

from .models import Block, Page


class PageTests(TestCase):
    fixtures = ["content"]

    def test_home_renders_three_columns(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        for col in ("col-left", "col-center", "col-right"):
            self.assertContains(r, col)

    def test_every_page_renders(self):
        for page in Page.objects.all():
            r = self.client.get(page.get_absolute_url())
            self.assertEqual(r.status_code, 200, page.slug)
            self.assertContains(r, page.title)

    def test_missing_page_is_404(self):
        self.assertEqual(self.client.get("/no-such-page/").status_code, 404)

    def test_markdown_is_rendered(self):
        p = Page.objects.create(slug="t", title="T")
        Block.objects.create(page=p, column="left", body="**bold**")
        self.assertContains(self.client.get("/t/"), "<strong>bold</strong>")
