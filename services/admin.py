"""Administration des services, avantages et prestations."""
from django.contrib import admin

from core.admin_mixins import DemoContentAdminMixin, ImagePreviewAdminMixin, PublishActionMixin
from core.admin_site import justsecur_admin_site
from services.models import Service, ServiceBenefit, ServiceOffering


class ServiceBenefitInline(admin.TabularInline):
    model = ServiceBenefit
    extra = 1
    fields = ("display_order", "title", "description")


class ServiceOfferingInline(admin.TabularInline):
    model = ServiceOffering
    extra = 1
    fields = ("display_order", "title", "description")


@admin.register(Service, site=justsecur_admin_site)
class ServiceAdmin(PublishActionMixin, DemoContentAdminMixin, ImagePreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "image"
    list_display = ("image_thumbnail", "name", "is_featured", "display_order", "is_published", "demo_badge")
    list_editable = ("is_featured", "display_order", "is_published")
    list_filter = ("is_published", "is_featured", "is_demo")
    search_fields = ("name", "short_description", "detailed_description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("image_preview_large",)
    inlines = [ServiceOfferingInline, ServiceBenefitInline]
    fieldsets = (
        ("Informations principales", {"fields": ("name", "slug", "icon_name", "short_description", "detailed_description")}),
        ("Visuel", {"fields": ("image", "image_preview_large", "image_alt")}),
        ("Visibilité & Ordre", {"fields": ("is_featured", "is_published", "display_order", "is_demo")}),
        ("SEO", {"fields": ("meta_title", "meta_description", "og_image"), "classes": ("collapse",)}),
    )
