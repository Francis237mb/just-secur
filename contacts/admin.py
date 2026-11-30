"""Administration des responsables, messages de contact et demandes de devis."""
from django.contrib import admin, messages
from django.utils.html import format_html

from contacts.models import CompanyContactPerson, ContactMessage, QuoteRequest, RequestNote
from core.admin_mixins import CSVExportMixin, ImagePreviewAdminMixin, PublishActionMixin
from core.admin_site import justsecur_admin_site


class RequestNoteInline(admin.TabularInline):
    model = RequestNote
    extra = 0
    readonly_fields = ("created_at", "author", "status_snapshot", "note")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


class StatusWorkflowAdminMixin:
    """Actions groupées et journalisation automatique des changements de statut."""

    def status_badge(self, obj):
        styles = {
            "nouvelle": ("#dbeafe", "#1e40af"),
            "en_cours": ("#fef3c7", "#92400e"),
            "traitee": ("#dcfce7", "#166534"),
            "cloturee": ("#e2e8f0", "#334155"),
        }
        bg, fg = styles.get(obj.status, ("#e2e8f0", "#334155"))
        return format_html(
            '<span style="display:inline-block;padding:3px 10px;border-radius:999px;'
            'background:{};color:{};font-size:11px;font-weight:600;">{}</span>',
            bg,
            fg,
            obj.get_status_display(),
        )
    status_badge.short_description = "Statut"

    @admin.action(description="Marquer : En cours de traitement")
    def action_mark_in_progress(self, request, queryset):
        updated = queryset.update(status="en_cours")
        self.message_user(request, f"{updated} demande(s) passée(s) en cours de traitement.", messages.INFO)

    @admin.action(description="Marquer : Traitée")
    def action_mark_done(self, request, queryset):
        updated = queryset.update(status="traitee")
        self.message_user(request, f"{updated} demande(s) marquée(s) comme traitée(s).", messages.SUCCESS)

    @admin.action(description="Marquer : Clôturée")
    def action_mark_closed(self, request, queryset):
        updated = queryset.update(status="cloturee")
        self.message_user(request, f"{updated} demande(s) clôturée(s).", messages.INFO)


@admin.register(CompanyContactPerson, site=justsecur_admin_site)
class CompanyContactPersonAdmin(PublishActionMixin, ImagePreviewAdminMixin, admin.ModelAdmin):
    image_field_name = "photo"
    list_display = ("image_thumbnail", "full_name", "department", "role_title", "phone", "email", "display_order", "is_published")
    list_editable = ("display_order", "is_published")
    list_filter = ("department", "is_published")
    search_fields = ("full_name", "role_title", "email", "phone")
    readonly_fields = ("image_preview_large",)


@admin.register(ContactMessage, site=justsecur_admin_site)
class ContactMessageAdmin(StatusWorkflowAdminMixin, CSVExportMixin, admin.ModelAdmin):
    list_display = ("reference", "full_name", "company", "subject", "service", "status_badge", "assigned_to", "created_at")
    list_filter = ("status", "service", "created_at")
    search_fields = ("reference", "full_name", "company", "email", "phone", "subject", "message")
    readonly_fields = ("reference", "created_at", "updated_at", "ip_hash")
    inlines = [RequestNoteInline]
    actions = ["action_mark_in_progress", "action_mark_done", "action_mark_closed", "action_export_csv"]
    csv_filename = "messages-contact-just-secur.csv"
    csv_export_fields = [
        ("reference", "Référence"),
        ("created_at", "Date"),
        ("full_name", "Nom complet"),
        ("company", "Entreprise"),
        ("email", "E-mail"),
        ("phone", "Téléphone"),
        ("service", "Service"),
        ("subject", "Sujet"),
        ("message", "Message"),
        ("status", "Statut"),
        ("assigned_to", "Responsable"),
        ("internal_notes", "Notes internes"),
    ]
    fieldsets = (
        ("Coordonnées & Message", {"fields": ("reference", ("full_name", "company"), ("email", "phone"), ("subject", "service"), "message")}),
        ("Suivi interne", {"fields": ("status", "assigned_to", "internal_notes")}),
        ("Métadonnées", {"fields": ("created_at", "updated_at", "ip_hash"), "classes": ("collapse",)}),
    )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change and ("status" in form.changed_data or "internal_notes" in form.changed_data):
            RequestNote.objects.create(
                contact_message=obj,
                author=request.user,
                status_snapshot=obj.status,
                note=obj.internal_notes or f"Statut mis à jour : {obj.get_status_display()}",
            )


@admin.register(QuoteRequest, site=justsecur_admin_site)
class QuoteRequestAdmin(StatusWorkflowAdminMixin, CSVExportMixin, admin.ModelAdmin):
    list_display = ("reference", "full_name", "company", "service", "building_type", "status_badge", "assigned_to", "created_at")
    list_filter = ("status", "service", "building_type", "created_at")
    search_fields = ("reference", "full_name", "company", "email", "phone", "site_city", "need_description")
    readonly_fields = ("reference", "created_at", "updated_at", "ip_hash")
    inlines = [RequestNoteInline]
    actions = ["action_mark_in_progress", "action_mark_done", "action_mark_closed", "action_export_csv"]
    csv_filename = "demandes-devis-just-secur.csv"
    csv_export_fields = [
        ("reference", "Référence"),
        ("created_at", "Date"),
        ("full_name", "Nom complet"),
        ("company", "Entreprise"),
        ("email", "E-mail"),
        ("phone", "Téléphone"),
        ("site_city", "Localisation du site"),
        ("service", "Service souhaité"),
        ("building_type", "Type de bâtiment"),
        ("estimated_budget", "Budget indicatif"),
        ("availability", "Disponibilités"),
        ("need_description", "Description du besoin"),
        ("status", "Statut"),
        ("assigned_to", "Responsable"),
        ("internal_notes", "Notes internes"),
    ]
    fieldsets = (
        ("Demandeur", {"fields": ("reference", ("full_name", "company"), ("email", "phone"), "site_city")}),
        ("Détails du projet", {"fields": (("service", "other_service_detail"), ("building_type", "estimated_budget"), "availability", "need_description", "attachment")}),
        ("Suivi commercial & technique", {"fields": ("status", "assigned_to", "internal_notes")}),
        ("Métadonnées", {"fields": ("created_at", "updated_at", "ip_hash"), "classes": ("collapse",)}),
    )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change and ("status" in form.changed_data or "internal_notes" in form.changed_data):
            RequestNote.objects.create(
                quote_request=obj,
                author=request.user,
                status_snapshot=obj.status,
                note=obj.internal_notes or f"Statut mis à jour : {obj.get_status_display()}",
            )
