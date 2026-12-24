from django.db import models


class Page(models.Model):
    """One page of the site, e.g. Home, About, Projects. Appears in the top nav."""

    # Each value is a template in pages/templates/pages/features/.
    FEATURE_CHOICES = [("flood", "Flood mapping (live status and radar images)")]

    slug = models.SlugField(
        unique=True,
        help_text='URL part, e.g. "about" -> /about/. Use "home" for the front page.',
    )
    title = models.CharField(max_length=100)
    nav_label = models.CharField(max_length=40, blank=True, help_text="Defaults to the title.")
    nav_order = models.PositiveIntegerField(default=10)
    show_in_nav = models.BooleanField(default=True)
    intro = models.TextField(blank=True, help_text="Markdown. Shown full-width above the three columns.")
    feature = models.CharField(
        max_length=40,
        blank=True,
        choices=FEATURE_CHOICES,
        help_text="Optional full-width section between the intro and the three columns.",
    )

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
        return "/" if self.is_home else f"/{self.slug}/"


class Block(models.Model):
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
