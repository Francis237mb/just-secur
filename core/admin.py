"""Configuration d'administration pour l'application core et les utilisateurs."""
from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group, User

from core.admin_mixins import (
    DemoContentAdminMixin,
    ImagePreviewAdminMixin,
    PublishActionMixin,
    SingletonAdminMixin,
)
from core.admin_site import justsecur_admin_site
from core.models import (
    HeroBanner,
    KeyFigure,
    LoginAttempt,
    PageConfiguration,
    SiteSettings,
    WhyChooseUsItem,
)

# Enregistrer User et Group sur le site d'administration personnalisé
justsecur_admin_site.register(User, UserAdmin)
justsecur_admin_site.register(Group, GroupAdmin)


@admin.register(SiteSettings, site=justsecur_admin_site)
class SiteSettingsAdmin(SingletonAdminMixin, ImagePreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "logo"
    readonly_fields = ("image_preview_large",)

    fieldsets = (
        (
            "Identité de l'entreprise",
            {
                "fields": (
                    "company_name",
                    "slogan",
                    "short_description",
                    "logo",
                    "image_preview_large",
                    "footer_logo",
                    "favicon",
                    ("primary_color", "accent_color"),
                )
            },
        ),
        (
            "Coordonnées & Horaires (laisser vide tant que non confirmé)",
            {
                "fields": (
                    ("phone_primary", "phone_secondary"),
                    ("email", "notification_email"),
                    "address",
                    ("postal_code", "city", "country"),
                    "opening_hours",
                )
            },
        ),
        (
            "Bouton WhatsApp flottant (masqué si numéro vide)",
            {
                "fields": ("whatsapp_number", "whatsapp_default_message"),
            },
        ),
        (
            "Carte de localisation (masquée si non renseignée)",
            {
                "fields": ("map_provider", "map_embed_url", ("latitude", "longitude")),
            },
        ),
        (
            "Réseaux sociaux (affichés uniquement si renseignés)",
            {
                "fields": ("facebook_url", "linkedin_url", "instagram_url", "youtube_url", "x_url"),
            },
        ),
        (
            "Appel à l'action final & Options",
            {
                "fields": ("cta_title", "cta_text", "cta_button_label", "footer_legal_notice", "demo_mode"),
            },
        ),
        (
            "SEO par défaut",
            {
                "fields": ("default_meta_title", "default_meta_description", "default_og_image"),
            },
        ),
    )


@admin.register(HeroBanner, site=justsecur_admin_site)
class HeroBannerAdmin(PublishActionMixin, DemoContentAdminMixin, ImagePreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "image"
    list_display = ("image_thumbnail", "title", "display_order", "is_published", "demo_badge", "updated_at")
    list_editable = ("display_order", "is_published")
    list_filter = ("is_published", "is_demo")
    search_fields = ("title", "subtitle", "eyebrow")
    readonly_fields = ("image_preview_large",)
    fieldsets = (
        ("Contenu du Hero", {"fields": ("eyebrow", "title", "subtitle", ("primary_cta_label", "secondary_cta_label"))}),
        ("Visuel", {"fields": ("image", "image_preview_large", "image_alt")}),
        ("Publication & Ordre", {"fields": ("is_published", "display_order", "is_demo")}),
    )


@admin.register(PageConfiguration, site=justsecur_admin_site)
class PageConfigurationAdmin(DemoContentAdminMixin, ImagePreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "banner_image"
    list_display = ("page_key", "title", "meta_title", "is_published", "demo_badge", "updated_at")
    list_filter = ("is_published", "page_key")
    search_fields = ("title", "subtitle", "body", "meta_title")
    readonly_fields = ("image_preview_large",)
    fieldsets = (
        ("Page & Textes", {"fields": ("page_key", "eyebrow", "title", "subtitle", "intro_text", "body")}),
        ("Bannière visuelle", {"fields": ("banner_image", "image_preview_large", "banner_alt")}),
        ("Référencement (SEO)", {"fields": ("meta_title", "meta_description", "og_image")}),
        ("Statut", {"fields": ("is_published", "is_demo")}),
    )


@admin.register(WhyChooseUsItem, site=justsecur_admin_site)
class WhyChooseUsItemAdmin(PublishActionMixin, DemoContentAdminMixin, admin.ModelAdmin):
    list_display = ("title", "icon_name", "display_order", "is_published", "demo_badge")
    list_editable = ("display_order", "is_published")
    list_filter = ("is_published", "is_demo")
    search_fields = ("title", "description")


@admin.register(KeyFigure, site=justsecur_admin_site)
class KeyFigureAdmin(PublishActionMixin, admin.ModelAdmin):
    list_display = ("value", "label", "icon_name", "display_order", "is_published")
    list_editable = ("display_order", "is_published")
    list_filter = ("is_published",)
    search_fields = ("value", "label")


@admin.register(LoginAttempt, site=justsecur_admin_site)
class LoginAttemptAdmin(admin.ModelAdmin):
    list_display = ("ip_address", "username", "attempts", "locked_until", "last_attempt_at")
    readonly_fields = ("ip_address", "username", "attempts", "locked_until", "last_attempt_at")
    search_fields = ("ip_address", "username")

    def has_add_permission(self, request):
        return False
