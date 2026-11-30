"""Vues de la page À propos JUST SECUR."""
from django.shortcuts import render
from django.views.decorators.http import require_GET

from about.models import AboutProfile, TeamMember, WorkMethodStep
from core.views import get_page_config


@require_GET
def about_view(request):
    page_cfg = get_page_config("about", "À propos de JUST SECUR")
    profile = AboutProfile.load()
    work_steps = WorkMethodStep.objects.filter(is_published=True).order_by("display_order", "step_number")
    team_members = TeamMember.objects.filter(is_published=True).order_by("display_order", "full_name")
    return render(
        request,
        "about/about.html",
        {
            "page_cfg": page_cfg,
            "profile": profile,
            "work_steps": work_steps,
            "team_members": team_members,
            "meta_title": page_cfg.meta_title or "À propos | JUST SECUR",
            "meta_description": page_cfg.meta_description,
        },
    )
