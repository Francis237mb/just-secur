"""Administration des témoignages clients."""
from django.contrib import admin

from core.admin_mixins import DemoContentAdminMixin, ImagePreviewAdminMixin, PublishActionMixin
from core.admin_site import justsecur_admin_site
from testimonials.models import Testimonial


@admin.register(Testimonial, site=justsecur_admin_site)
class TestimonialAdmin(PublishActionMixin, DemoContentAdminMixin, ImagePreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "photo"
    list_display = ("image_thumbnail", "client_name", "role_or_company", "rating", "display_order", "is_published", "demo_badge")
    list_editable = ("display_order", "is_published")
    list_filter = ("is_published", "is_demo", "rating")
    search_fields = ("client_name", "role_or_company", "content")
    readonly_fields = ("image_preview_large",)
