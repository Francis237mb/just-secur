"""Balises et filtres de gabarit réutilisables pour JUST SECUR."""
from urllib.parse import quote

from django import template

register = template.Library()


@register.filter
def split_paragraphs(value):
    """Découpe un texte multi-paragraphes sur les lignes vides."""
    if not value:
        return []
    blocks = [p.strip() for p in str(value).replace("\r\n", "\n").split("\n\n")]
    return [b for b in blocks if b]


@register.filter
def split_lines(value):
    """Découpe un texte ligne par ligne."""
    if not value:
        return []
    return [line.strip() for line in str(value).replace("\r\n", "\n").splitlines() if line.strip()]


@register.simple_tag
def whatsapp_url(number, message=""):
    """Construit le lien wa.me encodé proprement."""
    if not number:
        return ""
    digits = "".join(ch for ch in str(number) if ch.isdigit())
    if not digits:
        return ""
    if message:
        return f"https://wa.me/{digits}?text={quote(str(message))}"
    return f"https://wa.me/{digits}"


@register.simple_tag(takes_context=True)
def is_active_nav(context, url_name_prefix):
    """Retourne 'is-active' si la vue courante correspond au préfixe donné."""
    request = context.get("request")
    if not request or not getattr(request, "resolver_match", None):
        return ""
    view_name = request.resolver_match.view_name or ""
    if view_name == url_name_prefix or view_name.startswith(f"{url_name_prefix}:"):
        return "is-active"
    return ""
