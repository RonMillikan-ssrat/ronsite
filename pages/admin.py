from django.contrib import admin
from django.utils.html import format_html

from .models import Block, Page
from .templatetags.assets import asset


def image_preview(block):
    if not block.image:
        return "—"
    try:
        url = asset(block.image_static_path)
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
    list_display = ("title", "slug", "nav_order", "show_in_nav")
    list_editable = ("nav_order", "show_in_nav")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [BlockInline]


@admin.register(Block)
class BlockAdmin(admin.ModelAdmin):
    list_display = ("heading", "page", "column", "order")
    list_filter = ("page", "column")
    list_editable = ("column", "order")
