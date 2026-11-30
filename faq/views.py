"""Vues de la FAQ filtrable par catégorie JUST SECUR."""
from django.shortcuts import render
from django.views.decorators.http import require_GET

from core.views import get_page_config
from faq.models import FAQCategory, FAQItem


@require_GET
def faq_list_view(request):
    page_cfg = get_page_config("faq", "Questions fréquentes")
    categories = FAQCategory.objects.filter(is_published=True).order_by("display_order", "name")
    active_slug = request.GET.get("categorie", "").strip()
    active_category = categories.filter(slug=active_slug).first() if active_slug else None

    items_qs = FAQItem.objects.filter(is_published=True).select_related("category", "related_service")
    if active_category:
        items_qs = items_qs.filter(category=active_category)

    return render(
        request,
        "faq/faq_list.html",
        {
            "page_cfg": page_cfg,
            "categories": categories,
            "active_category": active_category,
            "faq_items": items_qs.order_by("category__display_order", "display_order", "id"),
            "meta_title": page_cfg.meta_title or "FAQ — Questions fréquentes | JUST SECUR",
            "meta_description": page_cfg.meta_description,
        },
    )
