"""Site d'administration personnalisé JUST SECUR avec tableau de bord et sécurité renforcée."""
from datetime import timedelta

from django.conf import settings
from django.contrib import admin, messages
from django.contrib.admin import AdminSite
from django.db.models import Count
from django.http import HttpResponseRedirect, JsonResponse
from django.urls import path, reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.signals import get_client_ip


def purge_all_demo_data():
    """Supprime proprement toutes les données marquées is_demo=True."""
    from core.models import HeroBanner, PageConfiguration, SiteSettings, WhyChooseUsItem
    from faq.models import FAQCategory, FAQItem
    from projects.models import Project, ProjectCategory
    from sectors.models import Sector
    from services.models import Service
    from testimonials.models import Testimonial

    counts = {}
    counts["Réalisations de démonstration"] = Project.objects.filter(is_demo=True).delete()[0]
    counts["Services de démonstration"] = Service.objects.filter(is_demo=True).delete()[0]
    counts["Secteurs de démonstration"] = Sector.objects.filter(is_demo=True).delete()[0]
    counts["Témoignages de démonstration"] = Testimonial.objects.filter(is_demo=True).delete()[0]
    counts["Questions FAQ de démonstration"] = FAQItem.objects.filter(is_demo=True).delete()[0]
    counts["Atouts de démonstration"] = WhyChooseUsItem.objects.filter(is_demo=True).delete()[0]
    counts["Bannières Hero de démonstration"] = HeroBanner.objects.filter(is_demo=True).delete()[0]
    counts["Pages de démonstration"] = PageConfiguration.objects.filter(is_demo=True).delete()[0]

    # Nettoyer les catégories de projets / FAQ orphelines si elles ne contiennent plus rien
    ProjectCategory.objects.filter(projects__isnull=True).delete()
    FAQCategory.objects.filter(items__isnull=True).delete()

    site_cfg = SiteSettings.load()
    if site_cfg.demo_mode:
        site_cfg.demo_mode = False
        site_cfg.save(update_fields=["demo_mode"])

    return sum(counts.values()), counts


class JustSecurAdminSite(AdminSite):
    site_header = "JUST SECUR — Administration"
    site_title = "Portail de gestion JUST SECUR"
    index_title = "Tableau de bord de gestion"
    enable_nav_sidebar = True

    def get_urls(self):
        custom_urls = [
            path(
                "purge-demo/",
                self.admin_view(self.purge_demo_view),
                name="purge_demo_data",
            ),
            path(
                "reorder-projects/",
                self.admin_view(self.reorder_projects_view),
                name="reorder_projects",
            ),
        ]
        return custom_urls + super().get_urls()

    @require_POST
    def purge_demo_view(self, request):
        if not request.user.is_superuser and not request.user.has_perm("projects.delete_project"):
            messages.error(request, "Vous n'avez pas les permissions requises pour supprimer les données de démonstration.")
            return HttpResponseRedirect(reverse("admin:index"))
        total, _ = purge_all_demo_data()
        messages.success(
            request,
            f"Données de démonstration supprimées ({total} enregistrement(s) retiré(s)). "
            "Vous pouvez maintenant publier vos contenus réels.",
        )
        return HttpResponseRedirect(reverse("admin:index"))

    @require_POST
    def reorder_projects_view(self, request):
        if not request.user.has_perm("projects.change_project"):
            return JsonResponse({"ok": False, "error": "Permission refusée"}, status=403)
        import json
        from projects.models import Project

        try:
            payload = json.loads(request.body.decode("utf-8"))
            ordered_ids = payload.get("ordered_ids", [])
            for idx, pk in enumerate(ordered_ids, start=1):
                Project.objects.filter(pk=int(pk)).update(display_order=idx)
            return JsonResponse({"ok": True})
        except Exception as exc:
            return JsonResponse({"ok": False, "error": str(exc)}, status=400)

    def login(self, request, extra_context=None):
        from core.models import LoginAttempt

        ip = get_client_ip(request)
        now = timezone.now()
        window = getattr(settings, "LOGIN_RATE_LIMIT_WINDOW_SECONDS", 900)
        locked = LoginAttempt.objects.filter(ip_address=ip, locked_until__gt=now).first()
        if request.method == "POST" and locked:
            remaining_min = max(1, int((locked.locked_until - now).total_seconds() // 60) + 1)
            extra = extra_context or {}
            extra["rate_limit_error"] = (
                f"Trop de tentatives de connexion échouées. Veuillez patienter environ {remaining_min} minute(s) avant de réessayer."
            )
            request.POST = request.POST.copy()
            request.POST["password"] = ""
            return super().login(request, extra_context=extra)

        # Nettoyer les tentatives expirées
        LoginAttempt.objects.filter(last_attempt_at__lt=now - timedelta(seconds=window * 2)).delete()
        return super().login(request, extra_context=extra_context)

    def index(self, request, extra_context=None):
        from contacts.models import ContactMessage, QuoteRequest
        from core.models import HeroBanner, WhyChooseUsItem
        from faq.models import FAQItem
        from projects.models import Project
        from sectors.models import Sector
        from services.models import Service
        from testimonials.models import Testimonial

        now = timezone.now()
        last_7_days = now - timedelta(days=7)
        last_30_days = now - timedelta(days=30)

        quotes_qs = QuoteRequest.objects.select_related("service", "assigned_to")
        messages_qs = ContactMessage.objects.select_related("service", "assigned_to")

        can_view_requests = (
            request.user.is_superuser
            or request.user.has_perm("contacts.view_quoterequest")
            or request.user.has_perm("contacts.view_contactmessage")
        )

        dashboard_stats = None
        if can_view_requests:
            quote_by_status = {
                row["status"]: row["total"]
                for row in quotes_qs.values("status").annotate(total=Count("id"))
            }
            msg_by_status = {
                row["status"]: row["total"]
                for row in messages_qs.values("status").annotate(total=Count("id"))
            }
            by_service = list(
                quotes_qs.values("service__name")
                .annotate(total=Count("id"))
                .order_by("-total")[:6]
            )
            dashboard_stats = {
                "quotes_total": quotes_qs.count(),
                "quotes_new": quote_by_status.get("nouvelle", 0),
                "quotes_in_progress": quote_by_status.get("en_cours", 0),
                "quotes_done": quote_by_status.get("traitee", 0),
                "quotes_closed": quote_by_status.get("cloturee", 0),
                "quotes_7d": quotes_qs.filter(created_at__gte=last_7_days).count(),
                "quotes_30d": quotes_qs.filter(created_at__gte=last_30_days).count(),
                "messages_total": messages_qs.count(),
                "messages_new": msg_by_status.get("nouvelle", 0),
                "messages_in_progress": msg_by_status.get("en_cours", 0),
                "messages_done": msg_by_status.get("traitee", 0),
                "messages_7d": messages_qs.filter(created_at__gte=last_7_days).count(),
                "by_service": by_service,
                "latest_quotes": quotes_qs[:5],
                "latest_messages": messages_qs[:5],
            }

        demo_total = (
            Project.objects.filter(is_demo=True).count()
            + Service.objects.filter(is_demo=True).count()
            + Sector.objects.filter(is_demo=True).count()
            + Testimonial.objects.filter(is_demo=True).count()
            + FAQItem.objects.filter(is_demo=True).count()
            + WhyChooseUsItem.objects.filter(is_demo=True).count()
            + HeroBanner.objects.filter(is_demo=True).count()
        )

        context = {
            **(extra_context or {}),
            "dashboard_stats": dashboard_stats,
            "demo_total": demo_total,
            "can_purge_demo": request.user.is_superuser or request.user.has_perm("projects.delete_project"),
            "can_add_project": request.user.has_perm("projects.add_project"),
            "can_add_service": request.user.has_perm("services.add_service"),
            "can_edit_settings": request.user.has_perm("core.change_sitesettings"),
        }
        return super().index(request, extra_context=context)


justsecur_admin_site = JustSecurAdminSite(name="admin")
# Remplacer le site admin par défaut afin que toutes les références utilisent le même portail
admin.site = justsecur_admin_site
admin.sites.site = justsecur_admin_site
