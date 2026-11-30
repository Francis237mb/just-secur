"""Administration des catégories et questions fréquentes."""
from django.contrib import admin

from core.admin_mixins import DemoContentAdminMixin, PublishActionMixin
from core.admin_site import justsecur_admin_site
from faq.models import FAQCategory, FAQItem


@admin.register(FAQCategory, site=justsecur_admin_site)
class FAQCategoryAdmin(PublishActionMixin, admin.ModelAdmin):
    list_display = ("name", "slug", "display_order", "is_published")
    list_editable = ("display_order", "is_published")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(FAQItem, site=justsecur_admin_site)
class FAQItemAdmin(PublishActionMixin, DemoContentAdminMixin, admin.ModelAdmin):
    list_display = ("question", "category", "related_service", "display_order", "is_published", "demo_badge")
    list_editable = ("display_order", "is_published")
    list_filter = ("is_published", "is_demo", "category", "related_service")
    search_fields = ("question", "answer")
