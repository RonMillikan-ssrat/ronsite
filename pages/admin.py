from django.contrib import admin
from django.utils.html import format_html

from .models import Block, Page
from .templatetags.assets import asset


def image_preview(item):
    """For a Block or a Page."""
    if not item.image:
        return "—"
    try:
        url = asset(item.image_static_path)
    except ValueError:
        return "File not found"
    return format_html('<img src="{}" alt="" style="max-height:120px;max-width:240px">', url)


image_preview.short_description = "Preview"


class BlockInline(admin.StackedInline):
    model = Block
    extra = 0
    fields = (("column", "order"), "heading", "body", ("link_url", "link_text"),
              "image", "image_alt", "image_caption", image_preview)
    readonly_fields = (image_preview,)


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    fields = ("title", "slug", "parent", "nav_label", ("nav_order", "show_in_nav"), "intro",
              "image", "image_alt", "image_caption", "image_credit", "image_fit", image_preview, "tools", "feature")
    readonly_fields = (image_preview,)
    list_display = ("title", "parent", "slug", "nav_order", "show_in_nav")
    list_filter = ("parent",)
    list_editable = ("nav_order", "show_in_nav")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [BlockInline]


@admin.register(Block)
class BlockAdmin(admin.ModelAdmin):
    list_display = ("heading", "page", "column", "order")
    list_filter = ("page", "column")
    list_editable = ("column", "order")
