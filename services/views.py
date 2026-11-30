"""Vues du catalogue et des fiches détaillées de services JUST SECUR."""
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET

from core.views import get_page_config
from faq.models import FAQItem
from services.models import Service


@require_GET
def service_list_view(request):
    page_cfg = get_page_config("services", "Nos services")
    services = Service.objects.filter(is_published=True).order_by("display_order", "name")
    return render(
        request,
        "services/service_list.html",
        {
            "page_cfg": page_cfg,
            "services": services,
            "meta_title": page_cfg.meta_title or "Nos services | JUST SECUR",
            "meta_description": page_cfg.meta_description,
        },
    )


@require_GET
def service_detail_view(request, slug):
    service = get_object_or_404(Service, slug=slug, is_published=True)
    benefits = service.benefits.all().order_by("display_order", "id")
    offerings = service.offerings.all().order_by("display_order", "id")
    related_faqs = FAQItem.objects.filter(is_published=True, related_service=service).order_by("display_order", "id")
    other_services = Service.objects.filter(is_published=True).exclude(pk=service.pk).order_by("display_order", "name")[:4]
    return render(
        request,
        "services/service_detail.html",
        {
            "service": service,
            "benefits": benefits,
            "offerings": offerings,
            "related_faqs": related_faqs,
            "other_services": other_services,
            "meta_title": service.meta_title or f"{service.name} | JUST SECUR",
            "meta_description": service.meta_description or service.short_description,
            "og_image_obj": service.og_image or service.image,
        },
    )
