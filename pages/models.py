from django.contrib.staticfiles import finders
from django.core.exceptions import ValidationError
from django.db import models

IMG_PREFIX = "pages/img/"


class ImageFields(models.Model):
    """An optional picture from pages/static/pages/img/, with its text."""

    image = models.CharField(
        max_length=200,
        blank=True,
        help_text='Optional. A file under pages/static/pages/img/, e.g. "site/headshot.jpg".',
    )
    image_alt = models.CharField(
        max_length=300,
        blank=True,
        help_text="Required with an image: what the image shows, for screen readers and search engines.",
    )
    image_caption = models.CharField(max_length=200, blank=True, help_text="Optional, shown under the image.")

    class Meta:
        abstract = True

    @property
    def image_static_path(self):
        """Path as Django's static system knows it, e.g. pages/img/site/headshot.jpg."""
        return f"{IMG_PREFIX}{self.image}" if self.image else ""

    def clean(self):
        super().clean()
        if self.image:
            self.image = self.image.strip().lstrip("/")
            if self.image.startswith(IMG_PREFIX):          # accept the long form too
                self.image = self.image[len(IMG_PREFIX):]
            if not finders.find(self.image_static_path):
                raise ValidationError({"image": f"No file at pages/static/{self.image_static_path}"})
            if not self.image_alt.strip():
                raise ValidationError({"image_alt": "Describe the image."})


class Page(ImageFields):
    """One page of the site, e.g. Home, About, Projects.

    A page with a parent is listed on it, with its image and intro, and lives under its
    address: the project pages are /projects/<slug>/.
    """

    # Each value is a template in pages/templates/pages/features/.
    FEATURE_CHOICES = [("flood", "Flood mapping (live status and radar images)")]

    slug = models.SlugField(
        unique=True,
        help_text='URL part, e.g. "about" -> /about/. Use "home" for the front page.',
    )
    title = models.CharField(max_length=100)
    parent = models.ForeignKey(
        "self",
        related_name="children",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        limit_choices_to={"parent": None},
        help_text="For a project page, choose Projects. The page is then listed there and not in the top menu.",
    )
    nav_label = models.CharField(max_length=40, blank=True, help_text="Defaults to the title.")
    nav_order = models.PositiveIntegerField(
        default=10, help_text="Lower numbers come first, in the top menu or in the parent's list.")
    show_in_nav = models.BooleanField(default=True)
    intro = models.TextField(blank=True, help_text="Markdown. Shown full-width above the three columns, "
                             "and beside the image in the parent's list.")
    feature = models.CharField(
        max_length=40,
        blank=True,
        choices=FEATURE_CHOICES,
        help_text="Optional full-width section between the intro and the three columns.",
    )

    image_credit = models.CharField(
        max_length=200, blank=True,
        help_text="Optional, for pictures or data made by others. Shown wherever the image is.")
    image_fit = models.CharField(
        max_length=7, choices=[("cover", "Crop to fill"), ("contain", "Show whole image")], default="cover",
        help_text="How the image sits in the parent's list. Use 'Show whole image' for charts and diagrams.")
    tools = models.CharField(
        max_length=300, blank=True,
        help_text='Shown as "Tools: ..." in the parent\'s list, e.g. "Python, PyTorch, Docker".')

    class Meta:
        ordering = ["nav_order", "title"]

    def __str__(self):
        return self.title

    @property
    def label(self):
        return self.nav_label or self.title

    @property
    def is_home(self):
        return self.slug == "home"

    @property
    def feature_template(self):
        return f"pages/features/{self.feature}.html" if self.feature else ""

    def get_absolute_url(self):
        if self.is_home:
            return "/"
        return f"/{self.parent.slug}/{self.slug}/" if self.parent else f"/{self.slug}/"

    def clean(self):
        super().clean()
        if self.parent and (self.is_home or self.parent.parent or self.children.exists()):
            raise ValidationError({"parent": "Pages go one level deep: a page with a parent can't have pages under it."})


class Block(ImageFields):
    """A content card placed in one of a page's three columns."""

    LEFT, CENTER, RIGHT = "left", "center", "right"
    COLUMN_CHOICES = [(LEFT, "Left"), (CENTER, "Center"), (RIGHT, "Right")]

    page = models.ForeignKey(Page, related_name="blocks", on_delete=models.CASCADE)
    column = models.CharField(max_length=6, choices=COLUMN_CHOICES, default=CENTER)
    order = models.PositiveIntegerField(default=10, help_text="Lower numbers appear first in the column.")
    heading = models.CharField(max_length=120, blank=True)
    body = models.TextField(blank=True, help_text="Markdown.")
    link_url = models.CharField(max_length=300, blank=True)
    link_text = models.CharField(max_length=80, blank=True)

    class Meta:
        ordering = ["page", "column", "order"]

    def __str__(self):
        return f"{self.page.slug} / {self.column} / {self.heading or '(untitled)'}"
