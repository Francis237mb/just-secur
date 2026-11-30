"""Vues des secteurs d'intervention JUST SECUR."""
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET

from core.views import get_page_config
from sectors.models import Sector


@require_GET
def sector_list_view(request):
    page_cfg = get_page_config("sectors", "Secteurs d'intervention")
    sectors = (
        Sector.objects.filter(is_published=True)
        .prefetch_related("recommended_services")
        .order_by("display_order", "name")
    )
    return render(
        request,
        "sectors/sector_list.html",
        {
            "page_cfg": page_cfg,
            "sectors": sectors,
            "meta_title": page_cfg.meta_title or "Secteurs d'intervention | JUST SECUR",
            "meta_description": page_cfg.meta_description,
        },
    )


@require_GET
def sector_detail_view(request, slug):
    sector = get_object_or_404(
        Sector.objects.prefetch_related("recommended_services"),
        slug=slug,
        is_published=True,
    )
    other_sectors = Sector.objects.filter(is_published=True).exclude(pk=sector.pk).order_by("display_order", "name")[:4]
    return render(
        request,
        "sectors/sector_detail.html",
        {
            "sector": sector,
            "recommended_services": sector.recommended_services.filter(is_published=True),
            "other_sectors": other_sectors,
            "meta_title": sector.meta_title or f"{sector.name} | Secteurs JUST SECUR",
            "meta_description": sector.meta_description or sector.short_description,
            "og_image_obj": sector.og_image or sector.image,
        },
    )
