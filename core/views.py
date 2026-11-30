"""Vues principales (Accueil, Pages légales, SEO technique, Erreurs 404/500)."""
from django.http import HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from core.models import HeroBanner, KeyFigure, PageConfiguration, SiteSettings, WhyChooseUsItem
from projects.models import Project
from sectors.models import Sector
from services.models import Service
from testimonials.models import Testimonial


def get_page_config(page_key: str, default_title: str = "") -> PageConfiguration:
    cfg = PageConfiguration.objects.filter(page_key=page_key).first()
    if cfg:
        return cfg
    return PageConfiguration(page_key=page_key, title=default_title or "JUST SECUR")


@require_GET
def home_view(request):
    site_settings = SiteSettings.load()
    page_cfg = get_page_config("home", site_settings.company_name)
    hero = HeroBanner.objects.filter(is_published=True).order_by("display_order", "-created_at").first()
    featured_services = Service.objects.filter(is_published=True, is_featured=True).order_by("display_order", "name")[:9]
    if not featured_services:
        featured_services = Service.objects.filter(is_published=True).order_by("display_order", "name")[:9]

    why_items = WhyChooseUsItem.objects.filter(is_published=True).order_by("display_order", "id")[:6]
    featured_projects = (
        Project.objects.filter(is_published=True, is_featured=True)
        .select_related("category")
        .order_by("display_order", "-completion_date")[:6]
    )
    if not featured_projects:
        featured_projects = (
            Project.objects.filter(is_published=True)
            .select_related("category")
            .order_by("display_order", "-completion_date")[:6]
        )

    sectors = Sector.objects.filter(is_published=True).order_by("display_order", "name")[:8]
    key_figures = [
        kf for kf in KeyFigure.objects.filter(is_published=True).order_by("display_order", "id")
        if kf.value and kf.value.strip()
    ]

    # Témoignages : jamais de faux témoignages par défaut.
    # Affiche les témoignages réels publiés ; sinon, affiche les exemples uniquement si demo_mode=True.
    real_testimonials = Testimonial.objects.filter(is_published=True, is_demo=False).order_by("display_order", "-created_at")
    showing_demo_testimonials = False
    if real_testimonials.exists():
        testimonials = real_testimonials[:6]
    elif site_settings.demo_mode:
        testimonials = Testimonial.objects.filter(is_published=True, is_demo=True).order_by("display_order", "id")[:3]
        showing_demo_testimonials = testimonials.exists()
    else:
        testimonials = Testimonial.objects.none()

    context = {
        "page_cfg": page_cfg,
        "hero": hero,
        "featured_services": featured_services,
        "why_items": why_items,
        "featured_projects": featured_projects,
        "sectors": sectors,
        "key_figures": key_figures,
        "testimonials": testimonials,
        "showing_demo_testimonials": showing_demo_testimonials,
        "meta_title": page_cfg.meta_title or site_settings.default_meta_title,
        "meta_description": page_cfg.meta_description or site_settings.default_meta_description,
    }
    return render(request, "core/home.html", context)


@require_GET
def legal_notice_view(request):
    page_cfg = get_page_config("legal", "Mentions légales")
    return render(
        request,
        "core/legal_page.html",
        {
            "page_cfg": page_cfg,
            "meta_title": page_cfg.meta_title or f"{page_cfg.title} | JUST SECUR",
            "meta_description": page_cfg.meta_description,
        },
    )


@require_GET
def privacy_policy_view(request):
    page_cfg = get_page_config("privacy", "Politique de confidentialité")
    return render(
        request,
        "core/legal_page.html",
        {
            "page_cfg": page_cfg,
            "meta_title": page_cfg.meta_title or f"{page_cfg.title} | JUST SECUR",
            "meta_description": page_cfg.meta_description,
        },
    )


@require_GET
def robots_txt_view(request):
    from django.conf import settings

    admin_path = "/" + getattr(settings, "ADMIN_URL", "portail-gestion-js/").lstrip("/")
    sitemap_url = request.build_absolute_uri("/sitemap.xml")
    lines = [
        "User-agent: *",
        "Allow: /",
        f"Disallow: {admin_path}",
        f"Sitemap: {sitemap_url}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain; charset=utf-8")


def custom_404_view(request, exception=None):
    return render(request, "errors/404.html", status=404)


def custom_500_view(request):
    return render(request, "errors/500.html", status=500)
