"""Vues du portfolio et des galeries de réalisations JUST SECUR."""
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET

from core.views import get_page_config
from projects.models import Project, ProjectCategory


@require_GET
def project_list_view(request):
    page_cfg = get_page_config("projects", "Nos réalisations")
    categories = ProjectCategory.objects.filter(is_published=True).order_by("display_order", "name")
    active_category_slug = request.GET.get("categorie", "").strip()

    projects_qs = Project.objects.filter(is_published=True).select_related("category", "service")
    active_category = None
    if active_category_slug:
        active_category = categories.filter(slug=active_category_slug).first()
        if active_category:
            projects_qs = projects_qs.filter(category=active_category)

    return render(
        request,
        "projects/project_list.html",
        {
            "page_cfg": page_cfg,
            "categories": categories,
            "active_category": active_category,
            "projects": projects_qs.order_by("display_order", "-completion_date", "-created_at"),
            "meta_title": page_cfg.meta_title or "Nos réalisations | JUST SECUR",
            "meta_description": page_cfg.meta_description,
        },
    )


@require_GET
def project_detail_view(request, slug):
    project = get_object_or_404(
        Project.objects.select_related("category", "service").prefetch_related("gallery_images"),
        slug=slug,
        is_published=True,
    )
    gallery_items = []
    if project.main_image:
        gallery_items.append(
            {
                "url": project.main_image.url,
                "caption": project.main_image_alt or project.title,
            }
        )
    for img in project.gallery_images.all().order_by("display_order", "id"):
        gallery_items.append(
            {
                "url": img.image.url,
                "caption": img.caption or project.title,
            }
        )

    related_projects = (
        Project.objects.filter(is_published=True, category=project.category)
        .exclude(pk=project.pk)
        .select_related("category")
        .order_by("display_order", "-completion_date")[:3]
    )

    return render(
        request,
        "projects/project_detail.html",
        {
            "project": project,
            "gallery_items": gallery_items,
            "related_projects": related_projects,
            "meta_title": project.meta_title or f"{project.title} | Réalisations JUST SECUR",
            "meta_description": project.meta_description or project.short_summary or project.prestation_type,
            "og_image_obj": project.og_image or project.main_image,
        },
    )
