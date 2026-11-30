"""Administration de la page À propos, méthode de travail et équipe."""
from django.contrib import admin

from about.models import AboutProfile, TeamMember, WorkMethodStep
from core.admin_mixins import ImagePreviewAdminMixin, PublishActionMixin, SingletonAdminMixin
from core.admin_site import justsecur_admin_site


@admin.register(AboutProfile, site=justsecur_admin_site)
class AboutProfileAdmin(SingletonAdminMixin, ImagePreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "image"
    readonly_fields = ("image_preview_large",)
    fieldsets = (
        ("Présentation générale", {"fields": ("intro_title", "intro_text", "image", "image_preview_large", "image_alt")}),
        ("Histoire & Identité", {"fields": ("history_title", "history_text", "mission_title", "mission_text", "vision_title", "vision_text")}),
        ("Valeurs, Engagements & Expertise", {"fields": ("values_title", "values_text", "commitments_title", "commitments_text", "expertise_title", "expertise_text")}),
    )


@admin.register(WorkMethodStep, site=justsecur_admin_site)
class WorkMethodStepAdmin(PublishActionMixin, admin.ModelAdmin):
    list_display = ("step_number", "title", "icon_name", "display_order", "is_published")
    list_editable = ("display_order", "is_published")
    list_filter = ("is_published",)
    search_fields = ("title", "description")


@admin.register(TeamMember, site=justsecur_admin_site)
class TeamMemberAdmin(PublishActionMixin, ImagePreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "photo"
    list_display = ("image_thumbnail", "full_name", "role", "display_order", "is_published")
    list_editable = ("display_order", "is_published")
    list_filter = ("is_published",)
    search_fields = ("full_name", "role", "email")
    readonly_fields = ("image_preview_large",)
