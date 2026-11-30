"""Mixins réutilisables pour l'administration JUST SECUR."""
import csv

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse, HttpResponseRedirect
from django.urls import reverse
from django.utils.html import format_html


class ImagePreviewAdminMixin:
    """Affiche une miniature dans la liste et un aperçu complet dans le formulaire."""

    image_field_name = "image"

    @admin.display(description="Aperçu")
    def image_thumbnail(self, obj):
        field = getattr(obj, self.image_field_name, None)
        if field and getattr(field, "url", None):
            return format_html(
                '<img src="{}" alt="" style="width:56px;height:42px;object-fit:cover;'
                'border-radius:6px;border:1px solid #e2e8f0;background:#f8fafc;" />',
                field.url,
            )
        return format_html(
            '<span style="display:inline-block;padding:4px 8px;border-radius:6px;'
            'background:#f1f5f9;color:#64748b;font-size:11px;">Sans image</span>'
        )

    @admin.display(description="Aperçu de l'image actuelle")
    def image_preview_large(self, obj):
        field = getattr(obj, self.image_field_name, None)
        if field and getattr(field, "url", None):
            return format_html(
                '<div style="margin:6px 0;">'
                '<img src="{}" alt="" style="max-width:360px;max-height:240px;'
                'object-fit:contain;border-radius:8px;border:1px solid #cbd5e1;padding:4px;background:#fff;" />'
                '<p style="margin:4px 0 0;color:#64748b;font-size:12px;">'
                "Pour remplacer cette image, sélectionnez simplement un nouveau fichier ci-dessus depuis votre appareil."
                "</p></div>",
                field.url,
            )
        return format_html('<span style="color:#64748b;">Aucune image importée pour le moment.</span>')


class PublishActionMixin:
    """Ajoute les actions groupées de publication et dépublication."""

    actions = ["action_publish", "action_unpublish"]

    @admin.action(description="Publier les éléments sélectionnés")
    def action_publish(self, request, queryset):
        updated = queryset.update(is_published=True)
        self.message_user(request, f"{updated} élément(s) publié(s) avec succès.", messages.SUCCESS)

    @admin.action(description="Dépublier les éléments sélectionnés")
    def action_unpublish(self, request, queryset):
        updated = queryset.update(is_published=False)
        self.message_user(request, f"{updated} élément(s) dépublié(s).", messages.INFO)


class DemoContentAdminMixin:
    """Affiche le statut démonstration (admin uniquement) et permet de purger la sélection."""

    @admin.display(description="Origine", boolean=False)
    def demo_badge(self, obj):
        if getattr(obj, "is_demo", False):
            return format_html(
                '<span style="display:inline-block;padding:2px 8px;border-radius:999px;'
                'background:#fef3c7;color:#92400e;font-size:11px;font-weight:600;">Démonstration</span>'
            )
        return format_html(
            '<span style="display:inline-block;padding:2px 8px;border-radius:999px;'
            'background:#dcfce7;color:#166534;font-size:11px;font-weight:600;">Réel</span>'
        )


class SingletonAdminMixin:
    """Empêche la création multiple pour les modèles de configuration unique."""

    def has_add_permission(self, request):
        return not self.model.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        if not self.has_view_or_change_permission(request):
            raise PermissionDenied
        obj, _ = self.model.objects.get_or_create(pk=1)
        url = reverse(f"admin:{self.model._meta.app_label}_{self.model._meta.model_name}_change", args=[obj.pk])
        return HttpResponseRedirect(url)


class CSVExportMixin:
    """Permet d'exporter la sélection au format CSV compatible Excel (UTF-8 BOM)."""

    csv_export_fields = []
    csv_filename = "export-just-secur.csv"

    @admin.action(description="Exporter la sélection en CSV")
    def action_export_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv; charset=utf-8-sig")
        response["Content-Disposition"] = f'attachment; filename="{self.csv_filename}"'
        response.write("\ufeff")
        writer = csv.writer(response, delimiter=";")

        headers = [label for _, label in self.csv_export_fields]
        writer.writerow(headers)

        for obj in queryset:
            row = []
            for field_name, _ in self.csv_export_fields:
                display_method = getattr(obj, f"get_{field_name}_display", None)
                if callable(display_method):
                    val = display_method()
                else:
                    val = getattr(obj, field_name, "")
                row.append(str(val) if val is not None else "")
            writer.writerow(row)
        return response
