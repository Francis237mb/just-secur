"""Vues de contact, demande de devis multi-étapes et notifications par e-mail."""
import logging

from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.core.mail import EmailMessage
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from contacts.forms import ContactForm, QuoteRequestForm
from contacts.models import CompanyContactPerson, QuoteRequest, RequestNote, hash_ip
from core.models import SiteSettings
from core.signals import get_client_ip
from core.views import get_page_config
from services.models import Service

logger = logging.getLogger("justsecur")


def is_rate_limited(request, scope: str, limit: int = 6, window_seconds: int = 300) -> bool:
    ip = get_client_ip(request)
    cache_key = f"rl:{scope}:{hash_ip(ip)}"
    count = cache.get(cache_key, 0)
    if count >= limit:
        return True
    cache.set(cache_key, count + 1, timeout=window_seconds)
    return False


def get_notification_recipients(site_settings: SiteSettings) -> list[str]:
    recipients = []
    if site_settings.notification_email:
        recipients.append(site_settings.notification_email)
    elif site_settings.email:
        recipients.append(site_settings.email)
    env_email = getattr(settings, "CONTACT_NOTIFICATION_EMAIL", "")
    if env_email and env_email not in recipients:
        recipients.append(env_email)
    return recipients


def send_contact_notifications(contact_msg, site_settings: SiteSettings):
    recipients = get_notification_recipients(site_settings)
    if recipients:
        try:
            subject = f"[JUST SECUR] Nouveau message ({contact_msg.reference}) — {contact_msg.subject}"
            body = (
                f"Nouveau message reçu depuis le site {site_settings.company_name}\n"
                f"Référence : {contact_msg.reference}\n"
                f"Nom : {contact_msg.full_name}\n"
                f"Entreprise : {contact_msg.company or 'Non renseignée'}\n"
                f"E-mail : {contact_msg.email}\n"
                f"Téléphone : {contact_msg.phone or 'Non renseigné'}\n"
                f"Service : {contact_msg.service.name if contact_msg.service else 'Non précisé'}\n\n"
                f"Message :\n{contact_msg.message}\n"
            )
            email = EmailMessage(
                subject=subject,
                body=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=recipients,
                reply_to=[contact_msg.email],
            )
            email.send(fail_silently=False)
        except Exception as exc:
            logger.error("Erreur lors de l'envoi de notification contact (%s) : %s", contact_msg.reference, exc)


def send_quote_notifications(quote_req, site_settings: SiteSettings):
    # 1. Confirmation au client
    try:
        client_subject = f"Confirmation de votre demande de devis {quote_req.reference} — {site_settings.company_name}"
        client_body = (
            f"Bonjour {quote_req.full_name},\n\n"
            f"Nous avons bien enregistré votre demande de devis sous la référence {quote_req.reference}.\n"
            f"Service concerné : {quote_req.service.name if quote_req.service else quote_req.other_service_detail}\n"
            f"Type de site : {quote_req.get_building_type_display()}\n\n"
            "Notre équipe technique et commerciale analyse votre besoin et reviendra vers vous dans les plus brefs délais.\n\n"
            f"Cordialement,\n{site_settings.company_name}"
        )
        EmailMessage(
            subject=client_subject,
            body=client_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[quote_req.email],
        ).send(fail_silently=False)
    except Exception as exc:
        logger.error("Erreur lors de l'envoi de confirmation client (%s) : %s", quote_req.reference, exc)

    # 2. Alerte interne entreprise
    recipients = get_notification_recipients(site_settings)
    if recipients:
        try:
            admin_subject = f"[JUST SECUR] Nouvelle demande de devis {quote_req.reference}"
            admin_body = (
                f"Nouvelle demande de devis enregistrée ({quote_req.reference})\n"
                f"Demandeur : {quote_req.full_name}\n"
                f"Entreprise : {quote_req.company or 'Non renseignée'}\n"
                f"E-mail : {quote_req.email}\n"
                f"Téléphone : {quote_req.phone}\n"
                f"Localisation : {quote_req.site_city or 'Non renseignée'}\n"
                f"Service : {quote_req.service.name if quote_req.service else quote_req.other_service_detail}\n"
                f"Bâtiment : {quote_req.get_building_type_display()}\n"
                f"Budget indicatif : {quote_req.get_estimated_budget_display() or 'Non précisé'}\n"
                f"Disponibilités : {quote_req.availability or 'Non précisées'}\n\n"
                f"Description :\n{quote_req.need_description}\n"
            )
            EmailMessage(
                subject=admin_subject,
                body=admin_body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=recipients,
                reply_to=[quote_req.email],
            ).send(fail_silently=False)
        except Exception as exc:
            logger.error("Erreur lors de l'envoi d'alerte devis (%s) : %s", quote_req.reference, exc)


@require_http_methods(["GET", "POST"])
def contact_view(request):
    page_cfg = get_page_config("contact", "Contactez JUST SECUR")
    site_settings = SiteSettings.load()
    contact_people = CompanyContactPerson.objects.filter(is_published=True).order_by("display_order", "department")

    if request.method == "POST":
        if is_rate_limited(request, "contact"):
            messages.error(
                request,
                "Vous avez envoyé plusieurs messages en peu de temps. Veuillez patienter quelques minutes avant de réessayer.",
            )
            form = ContactForm(request.POST)
        else:
            form = ContactForm(request.POST)
            if form.is_valid():
                contact_msg = form.save(commit=False)
                contact_msg.ip_hash = hash_ip(get_client_ip(request))
                contact_msg.save()
                RequestNote.objects.create(
                    contact_message=contact_msg,
                    status_snapshot="nouvelle",
                    note="Message soumis via le formulaire public.",
                )
                send_contact_notifications(contact_msg, site_settings)
                messages.success(
                    request,
                    f"Votre message a bien été transmis sous la référence {contact_msg.reference}. Nous vous répondrons rapidement.",
                )
                return redirect("contacts:contact")
            else:
                messages.error(request, "Veuillez vérifier les champs indiqués ci-dessous.")
    else:
        initial = {}
        service_slug = request.GET.get("service", "").strip()
        if service_slug:
            svc = Service.objects.filter(slug=service_slug, is_published=True).first()
            if svc:
                initial["service"] = svc
        form = ContactForm(initial=initial)

    return render(
        request,
        "contacts/contact.html",
        {
            "page_cfg": page_cfg,
            "form": form,
            "contact_people": contact_people,
            "meta_title": page_cfg.meta_title or "Contact | JUST SECUR",
            "meta_description": page_cfg.meta_description,
        },
    )


@require_http_methods(["GET", "POST"])
def quote_request_view(request):
    page_cfg = get_page_config("quote", "Demander un devis")
    site_settings = SiteSettings.load()

    if request.method == "POST":
        if is_rate_limited(request, "quote"):
            messages.error(
                request,
                "Limite temporaire atteinte. Veuillez patienter quelques minutes avant d'envoyer une nouvelle demande.",
            )
            form = QuoteRequestForm(request.POST, request.FILES)
        else:
            form = QuoteRequestForm(request.POST, request.FILES)
            if form.is_valid():
                quote_req = form.save(commit=False)
                quote_req.ip_hash = hash_ip(get_client_ip(request))
                quote_req.save()
                RequestNote.objects.create(
                    quote_request=quote_req,
                    status_snapshot="nouvelle",
                    note="Demande de devis soumise via le formulaire en ligne.",
                )
                send_quote_notifications(quote_req, site_settings)
                return redirect("contacts:quote_success", reference=quote_req.reference)
            else:
                messages.error(request, "Certaines informations requises sont manquantes ou invalides.")
    else:
        initial = {}
        service_slug = request.GET.get("service", "").strip()
        if service_slug:
            svc = Service.objects.filter(slug=service_slug, is_published=True).first()
            if svc:
                initial["service"] = svc
        form = QuoteRequestForm(initial=initial)

    return render(
        request,
        "contacts/quote.html",
        {
            "page_cfg": page_cfg,
            "form": form,
            "meta_title": page_cfg.meta_title or "Demander un devis | JUST SECUR",
            "meta_description": page_cfg.meta_description,
        },
    )


@require_GET
def quote_success_view(request, reference):
    quote_req = get_object_or_404(QuoteRequest, reference=reference)
    return render(
        request,
        "contacts/quote_success.html",
        {
            "quote_req": quote_req,
            "meta_title": f"Demande {quote_req.reference} enregistrée | JUST SECUR",
        },
    )
