import re

from django.contrib.staticfiles import finders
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

    def test_flood_feature_is_only_on_projects(self):
        self.assertContains(self.client.get("/projects/"), 'id="flood-status"')
        self.assertNotContains(self.client.get("/"), 'id="flood-status"')

    def test_flood_images_exist_and_are_credited(self):
        html = self.client.get("/projects/").content.decode()
        images = set(re.findall(r"/static/(pages/img/flood/[\w-]+\.webp)", html))
        self.assertEqual(len(images), 10)
        for path in images:
            self.assertIsNotNone(finders.find(path), path)
        self.assertIn("creativecommons.org/licenses/by/4.0/", html)

    def test_static_files_have_a_version(self):
        for page in Page.objects.all():
            html = self.client.get(page.get_absolute_url()).content.decode()
            urls = re.findall(r'(?:src|href)="(/static/[^"]+)"', html)
            self.assertTrue(urls)
            for url in urls:
                self.assertRegex(url, r"\?v=[0-9a-f]{10}$")


class BlockImageTests(TestCase):
    def setUp(self):
        self.page = Page.objects.create(slug="imgtest", title="Img")

    def test_image_renders_with_alt_and_hash(self):
        Block.objects.create(page=self.page, column="left", heading="Pic",
                             image="flood/namib-radar.webp", image_alt="Dunes from radar",
                             image_caption="Namib")
        r = self.client.get("/imgtest/")
        self.assertContains(r, '/static/pages/img/flood/namib-radar.webp?v=')
        self.assertContains(r, 'alt="Dunes from radar"')
        self.assertContains(r, "<figcaption>Namib</figcaption>")

    def test_clean_rejects_missing_file_and_missing_alt(self):
        from django.core.exceptions import ValidationError
        b = Block(page=self.page, image="site/nope.jpg", image_alt="x")
        with self.assertRaises(ValidationError):
            b.clean()
        b = Block(page=self.page, image="flood/namib-radar.webp")
        with self.assertRaises(ValidationError):
            b.clean()

    def test_clean_accepts_long_form_path(self):
        b = Block(page=self.page, image="/pages/img/flood/namib-radar.webp", image_alt="x")
        b.clean()
        self.assertEqual(b.image, "flood/namib-radar.webp")
