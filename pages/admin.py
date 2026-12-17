from django.contrib import admin

from .models import Block, Page


class BlockInline(admin.StackedInline):
    model = Block
    extra = 0
    fields = (("column", "order"), "heading", "body", ("link_url", "link_text"))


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
