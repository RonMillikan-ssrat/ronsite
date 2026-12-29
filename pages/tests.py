import io
import json
import re
import tempfile
from pathlib import Path
from unittest import mock

from django.contrib.staticfiles import finders
from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase, override_settings

from . import flood
from .models import Block, Page


FLOOD = "/projects/flood-mapping/"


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

    def test_flood_feature_is_only_on_its_page(self):
        self.assertContains(self.client.get(FLOOD), 'id="flood-status"')
        self.assertNotContains(self.client.get("/projects/"), 'id="flood-status"')
        self.assertNotContains(self.client.get("/"), 'id="flood-status"')

    def test_flood_images_exist_and_are_credited(self):
        html = self.client.get(FLOOD).content.decode()
        images = set(re.findall(r"/static/(pages/img/flood/[\w-]+\.webp)", html))
        self.assertEqual(len(images), 10)
        for path in images:
            self.assertIsNotNone(finders.find(path), path)
        self.assertIn("creativecommons.org/licenses/by/4.0/", html)

    def test_first_model_is_only_on_the_progress_page(self):
        html = self.client.get(FLOOD).content.decode()
        self.assertIn(f'href="{FLOOD}progress/"', html)
        self.assertNotIn("img/flood/first-model/", html)
        self.assertNotIn("ersion 1", html)
        r = self.client.get(f"{FLOOD}progress/")
        self.assertContains(r, f'class="back-link" href="{FLOOD}"')
        self.assertContains(r, "/static/pages/img/flood/progress.webp?v=")
        images = set(re.findall(r"/static/(pages/img/flood/first-model/[\w-]+\.webp)", r.content.decode()))
        self.assertEqual(len(images), 5)
        for path in images:
            self.assertIsNotNone(finders.find(path), path)

    def test_static_files_have_a_version(self):
        for page in Page.objects.all():
            html = self.client.get(page.get_absolute_url()).content.decode()
            urls = re.findall(r'(?:src|href)="(/static/[^"]+)"', html)
            self.assertTrue(urls)
            for url in urls:
                self.assertRegex(url, r"\?v=[0-9a-f]{10}$")


class ProjectMenuTests(TestCase):
    fixtures = ["content"]

    def test_projects_lists_every_project_page(self):
        html = self.client.get("/projects/").content.decode()
        children = Page.objects.filter(parent__slug="projects")
        self.assertGreater(len(children), 0)
        for page in children:
            self.assertIn(f'href="/projects/{page.slug}/"', html)
            if page.image:
                self.assertIn(f"/static/{page.image_static_path}?v=", html)

    def test_fin_doc_ai_is_third(self):
        slugs = list(Page.objects.filter(parent__slug="projects").values_list("slug", flat=True))
        self.assertEqual(slugs[2], "fin-doc-ai")
        html = self.client.get("/projects/").content.decode()
        positions = [html.index(f'href="/projects/{s}/"') for s in slugs]
        self.assertEqual(positions, sorted(positions))

    def test_tools_line_shows_only_when_set(self):
        html = self.client.get("/projects/").content.decode()
        with_tools = Page.objects.filter(parent__slug="projects").exclude(tools="")
        self.assertGreater(len(with_tools), 0)
        self.assertEqual(html.count('class="menu-tools"'), len(with_tools))
        for page in with_tools:
            self.assertIn(f"<strong>Tools:</strong> {page.tools}", html)

    def test_chart_image_is_not_cropped(self):
        html = self.client.get("/projects/").content.decode()
        self.assertRegex(html, r'class="menu-img-contain" src="/static/pages/img/site/fin-doc-ai-progression\.webp')

    def test_content_is_valid(self):
        """The checks the admin makes, for content.json edited by hand."""
        for item in [*Page.objects.all(), *Block.objects.all()]:
            item.clean()

    def test_project_page_is_only_under_its_parent(self):
        r = self.client.get("/projects/segyscope/")
        self.assertContains(r, 'class="back-link" href="/projects/"')
        self.assertContains(r, '<a href="/projects/" aria-current="true">')
        for url in ("/segyscope/", "/about/segyscope/", "/projects/about/"):
            self.assertEqual(self.client.get(url).status_code, 404, url)

    def test_pages_go_one_level_deep(self):
        from django.core.exceptions import ValidationError
        page = Page(slug="x", title="X", parent=Page.objects.get(slug="segyscope"))
        with self.assertRaises(ValidationError):
            page.clean()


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


class FloodCaptionTests(SimpleTestCase):
    def test_percent_never_rounds_something_to_nothing(self):
        shares = (0, 0.00008, 0.0169, 0.0996, 0.61, 1)
        self.assertEqual([flood.percent(x) for x in shares],
                         ["0%", "less than 0.1%", "1.7%", "10.0%", "61%", "100%"])

    def test_result_says_what_the_scores_say(self):
        def result(marked, found, wrong):
            return flood.result({"water_frac": marked, "recall": found, "false_water_rate": wrong})

        self.assertEqual(result(0.0, 0.0, 0.0),
                         "The model marked no water, although there is known permanent water here.")
        self.assertEqual(result(0.21, 0.147, 0.214),
                         "The model marked 21% of the scene as water and found 15% of the known permanent "
                         "water. It also marked 21% of the land that is normally dry.")
        self.assertEqual(result(0.0, None, 0.0),
                         "The model marked no water. There is almost no known permanent water here.")
        self.assertEqual(result(0.05, None, None), "The model marked 5.0% of the scene as water.")

    def test_position(self):
        self.assertEqual(flood.position(-1.001, 32.6), "1.0° S, 32.6° E")


class FetchFloodRunTests(TestCase):
    """The command against a status.json on disk, writing into a throwaway site."""

    fixtures = ["content"]
    WEBP = b"RIFF\x00\x00\x00\x00WEBP"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.bucket, self.site = Path(tmp.name, "bucket"), Path(tmp.name, "site")
        (self.bucket / "pictures").mkdir(parents=True)
        self.images = self.site / "pages" / "static" / flood.IMAGE_DIR
        (self.site / "pages" / "data").mkdir(parents=True)
        self.latest = self.site / "pages" / "data" / "flood_latest.json"
        latest = mock.patch.object(flood, "LATEST", self.latest)
        latest.start()
        self.addCleanup(latest.stop)
        base = override_settings(BASE_DIR=self.site)
        base.enable()
        self.addCleanup(base.disable)

    def scene(self, name, **extra):
        pictures = {"width": 1200, "height": 900, "lat": 46.4, "lon": 52.3}
        for kind in ("radar", "water"):
            pictures[kind] = f"pictures/{name}-{kind}.webp"
            (self.bucket / pictures[kind]).write_bytes(self.WEBP + name.encode())
        return {"scene": name, "acquired": "2026-09-04T22:02:28Z", "water_frac_unet": 0.1,
                "accuracy": {"recall": 0.5, "false_water_rate": 0.0}, "pictures": pictures, **extra}

    def fetch(self, run_id, scenes, model=None):
        (self.bucket / "status.json").write_text(json.dumps({
            "model": model or {"version": "1"},
            "last_run": {"run_id": run_id, "finished": "2026-12-25T23:21:11+00:00"},
            "scenes": scenes,
        }))
        out = io.StringIO()
        call_command("fetch_flood_run", source=(self.bucket / "status.json").as_uri(), stdout=out)
        return out.getvalue()

    A = "ICEYE_AAAAAA_20260904T220228Z_1_X49_SC"
    B = "ICEYE_BBBBBB_20260905T220228Z_2_X49_SC"

    def test_pictures_are_copied_and_old_ones_removed(self):
        self.assertIn("1 scenes copied", self.fetch("r1", [self.scene(self.A)]))
        run = json.loads(self.latest.read_text())
        run["scenes"][0]["place"] = "Caspian Sea"
        self.latest.write_text(json.dumps(run))

        self.fetch("r2", [self.scene(self.B), self.scene(self.A)])
        run = json.loads(self.latest.read_text())
        self.assertEqual([s["place"] for s in run["scenes"]], ["", "Caspian Sea"])  # kept

        self.fetch("r3", [self.scene(self.B)])
        self.assertEqual(sorted(p.name for p in self.images.iterdir()),
                         ["bbbbbb-20260905-radar.webp", "bbbbbb-20260905-water.webp"])

    def test_nothing_changes_without_new_scenes_or_pictures(self):
        self.fetch("r1", [self.scene(self.A)])
        before = self.latest.read_text()
        self.assertIn("no new scenes", self.fetch("r2", [self.scene(self.A)]))
        self.assertIn("no pictures", self.fetch("r3", [self.scene(self.B, pictures=None)]))
        self.assertEqual(self.latest.read_text(), before)

    def test_a_model_without_a_version_is_named(self):
        self.fetch("r1", [self.scene(self.A)])
        self.assertIn("1 scenes copied",
                      self.fetch("r2", [self.scene(self.A)], model={"resolved": "floodintel-resunet-joint2"}))
        self.assertEqual(json.loads(self.latest.read_text())["model_version"], "floodintel-resunet-joint2")

    def test_a_bad_file_or_name_changes_nothing(self):
        self.fetch("r1", [self.scene(self.A)])
        before = self.latest.read_text()
        bad = self.scene(self.B)
        (self.bucket / bad["pictures"]["water"]).write_bytes(b"<html>not an image</html>")
        with self.assertRaisesMessage(CommandError, "not a WebP"):
            self.fetch("r2", [bad])
        with self.assertRaisesMessage(CommandError, "unexpected scene name"):
            self.fetch("r2", [self.scene(self.A, scene="../../x")])
        with self.assertRaisesMessage(CommandError, "unexpected run id"):
            self.fetch("r2; rm", [self.scene(self.B)])
        self.assertEqual(self.latest.read_text(), before)
        self.assertEqual(len(list(self.images.iterdir())), 2)

    def test_page_works_without_a_run(self):
        self.assertNotContains(self.client.get(FLOOD), "Latest run")


class FloodLatestTests(TestCase):
    """What is in the repository now, which a run's pull request replaces."""

    fixtures = ["content"]

    def test_section_shows_the_run_in_the_repository(self):
        run = flood.latest()
        if run is None:
            self.skipTest("no run in the repository")
        html = self.client.get(FLOOD).content.decode()
        self.assertIn("Latest run", html)
        for scene in run["scenes"]:
            for kind in ("radar", "water"):
                self.assertIsNotNone(finders.find(scene[kind]), scene[kind])
                self.assertIn(f"/static/{scene[kind]}?v=", html)

    def test_pull_request_text(self):
        if flood.latest() is None:
            self.skipTest("no run in the repository")
        out = io.StringIO()
        call_command("describe_flood_run", "o/r", "flood-run/x", stdout=out)
        self.assertIn("https://raw.githubusercontent.com/o/r/flood-run/x/pages/static/pages/img/flood/latest/",
                      out.getvalue())
        self.assertIn("https://github.com/o/r/edit/flood-run/x/pages/data/flood_latest.json", out.getvalue())


class CanonicalTests(TestCase):
    fixtures = ["content"]

    def test_pages_name_main_domain_as_canonical(self):
        from django.conf import settings
        r = self.client.get("/about/")
        self.assertContains(r, f'<link rel="canonical" href="https://{settings.SITE_DOMAIN}/about/">')
