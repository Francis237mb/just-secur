"""Administration des secteurs d'intervention."""
from django.contrib import admin

from core.admin_mixins import DemoContentAdminMixin, ImagePreviewAdminMixin, PublishActionMixin
from core.admin_site import justsecur_admin_site
from sectors.models import Sector


@admin.register(Sector, site=justsecur_admin_site)
class SectorAdmin(PublishActionMixin, DemoContentAdminMixin, ImagePreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "image"
    list_display = ("image_thumbnail", "name", "icon_name", "display_order", "is_published", "demo_badge")
    list_editable = ("display_order", "is_published")
    list_filter = ("is_published", "is_demo")
    search_fields = ("name", "short_description", "description")
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("recommended_services",)
    readonly_fields = ("image_preview_large",)
    fieldsets = (
        ("Secteur", {"fields": ("name", "slug", "icon_name", "short_description", "description")}),
        ("Services recommandés", {"fields": ("recommended_services",)}),
        ("Visuel", {"fields": ("image", "image_preview_large", "image_alt")}),
        ("Publication & Ordre", {"fields": ("is_published", "display_order", "is_demo")}),
        ("SEO", {"fields": ("meta_title", "meta_description", "og_image"), "classes": ("collapse",)}),
    )
