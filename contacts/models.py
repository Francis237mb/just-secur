"""Modèles de contacts, responsables, messages et demandes de devis JUST SECUR."""
import hashlib
import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from core.models import OrderedModel, PublishableModel, TimeStampedModel
from core.utils.images import optimize_image_field, safe_upload_path, validate_uploaded_image


def validate_quote_attachment(file_obj):
    """Valide l'extension et la taille d'une pièce jointe de demande de devis."""
    if not file_obj:
        return
    max_mb = getattr(settings, "MAX_QUOTE_ATTACHMENT_MB", 5)
    if file_obj.size > max_mb * 1024 * 1024:
        raise ValidationError(f"La pièce jointe ne doit pas dépasser {max_mb} Mo.")
    ext = Path(file_obj.name).suffix.lower()
    allowed = getattr(
        settings,
        "ALLOWED_QUOTE_ATTACHMENT_EXTENSIONS",
        [".pdf", ".jpg", ".jpeg", ".png", ".webp", ".doc", ".docx"],
    )
    if ext not in allowed:
        raise ValidationError(
            f"Type de fichier non autorisé ({ext}). Formats acceptés : {', '.join(allowed)}."
        )


def quote_attachment_upload_path(instance, filename):
    ext = Path(filename).suffix.lower() or ".pdf"
    return f"uploads/quotes/{timezone.now():%Y/%m}/{uuid.uuid4().hex[:12]}{ext}"


def hash_ip(ip_address: str) -> str:
    if not ip_address:
        return ""
    return hashlib.sha256(f"{settings.SECRET_KEY[:16]}:{ip_address}".encode("utf-8")).hexdigest()[:32]


REQUEST_STATUS_CHOICES = [
    ("nouvelle", "Nouvelle"),
    ("en_cours", "En cours de traitement"),
    ("traitee", "Traitée"),
    ("cloturee", "Clôturée"),
]


class CompanyContactPerson(TimeStampedModel, PublishableModel, OrderedModel):
    """Fiche responsable ou service de l'entreprise (aucune fiche fictive)."""

    DEPARTMENT_CHOICES = [
        ("direction", "Direction générale"),
        ("commercial", "Service commercial & devis"),
        ("technique", "Service technique & interventions"),
        ("sav", "Assistance & SAV"),
    ]

    department = models.CharField("Pôle / Service", max_length=30, choices=DEPARTMENT_CHOICES)
    full_name = models.CharField("Nom et prénom", max_length=120)
    role_title = models.CharField("Fonction exacte", max_length=140)
    phone = models.CharField("Téléphone", max_length=40, blank=True)
    email = models.EmailField("Adresse e-mail", blank=True)
    photo = models.ImageField(
        "Photo (optionnelle)",
        upload_to=safe_upload_path("contacts"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )

    class Meta:
        verbose_name = "Responsable / Contact interne"
        verbose_name_plural = "Responsables & pôles de contact"
        ordering = ["display_order", "department", "full_name"]

    def __str__(self):
        return f"{self.full_name} ({self.get_department_display()})"

    def save(self, *args, **kwargs):
        if self.photo and hasattr(self.photo, "file"):
            optimize_image_field(self.photo, max_width=600, max_height=600)
        super().save(*args, **kwargs)


class ContactMessage(TimeStampedModel):
    """Message reçu depuis le formulaire de contact public."""

    reference = models.CharField("Référence", max_length=24, unique=True, editable=False)
    full_name = models.CharField("Nom et prénom", max_length=140)
    company = models.CharField("Entreprise", max_length=140, blank=True)
    email = models.EmailField("Adresse e-mail")
    phone = models.CharField("Téléphone", max_length=40, blank=True)
    subject = models.CharField("Sujet", max_length=180)
    service = models.ForeignKey(
        "services.Service",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contact_messages",
        verbose_name="Type de service",
    )
    message = models.TextField("Message")

    # Suivi interne
    status = models.CharField(
        "Statut de suivi",
        max_length=20,
        choices=REQUEST_STATUS_CHOICES,
        default="nouvelle",
        db_index=True,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_contact_messages",
        verbose_name="Responsable assigné",
    )
    internal_notes = models.TextField("Notes internes", blank=True)
    ip_hash = models.CharField("Empreinte IP", max_length=32, blank=True, editable=False)

    class Meta:
        verbose_name = "Message de contact"
        verbose_name_plural = "Messages de contact"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} — {self.full_name} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if not self.reference:
            stamp = timezone.now().strftime("%Y%m%d")
            self.reference = f"MSG-{stamp}-{uuid.uuid4().hex[:4].upper()}"
        super().save(*args, **kwargs)


class QuoteRequest(TimeStampedModel):
    """Demande de devis multi-étapes enregistrée avec numéro de référence unique."""

    BUILDING_TYPE_CHOICES = [
        ("particulier", "Résidence / Maison individuelle"),
        ("bureau", "Entreprise / Bureaux"),
        ("commerce", "Commerce / Magasin"),
        ("industrie", "Industrie / Entrepôt"),
        ("ecole", "Établissement scolaire / universitaire"),
        ("hotel", "Hôtel / Restaurant"),
        ("administration", "Administration / Institution"),
        ("chantier", "Chantier / Site professionnel"),
        ("autre", "Autre type de site"),
    ]

    BUDGET_CHOICES = [
        ("", "Non précisé / À définir après étude"),
        ("moins_1000", "Budget initial / Petit équipement"),
        ("1000_5000", "Projet standard"),
        ("5000_15000", "Projet intermédiaire multi-zones"),
        ("plus_15000", "Infrastructure complète / Site étendu"),
    ]

    reference = models.CharField("Numéro de référence", max_length=24, unique=True, editable=False)
    full_name = models.CharField("Nom et prénom", max_length=140)
    company = models.CharField("Entreprise / Organisation", max_length=140, blank=True)
    email = models.EmailField("Adresse e-mail")
    phone = models.CharField("Téléphone", max_length=40)
    site_city = models.CharField("Ville / Localisation du site", max_length=140, blank=True)

    service = models.ForeignKey(
        "services.Service",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="quote_requests",
        verbose_name="Service souhaité",
    )
    other_service_detail = models.CharField("Précision sur le besoin / autre service", max_length=180, blank=True)
    building_type = models.CharField("Type de bâtiment ou de site", max_length=30, choices=BUILDING_TYPE_CHOICES)
    need_description = models.TextField("Description détaillée du besoin")
    estimated_budget = models.CharField("Enveloppe budgétaire indicative", max_length=30, choices=BUDGET_CHOICES, blank=True)
    availability = models.CharField("Disponibilités souhaitées pour visite / intervention", max_length=200, blank=True)
    attachment = models.FileField(
        "Pièce jointe (plan, cahier des charges, photo)",
        upload_to=quote_attachment_upload_path,
        blank=True,
        null=True,
        validators=[validate_quote_attachment],
    )

    # Suivi interne
    status = models.CharField(
        "Statut de suivi",
        max_length=20,
        choices=REQUEST_STATUS_CHOICES,
        default="nouvelle",
        db_index=True,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_quote_requests",
        verbose_name="Responsable assigné",
    )
    internal_notes = models.TextField("Notes internes", blank=True)
    ip_hash = models.CharField("Empreinte IP", max_length=32, blank=True, editable=False)

    class Meta:
        verbose_name = "Demande de devis"
        verbose_name_plural = "Demandes de devis"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} — {self.full_name} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if not self.reference:
            stamp = timezone.now().strftime("%Y%m%d")
            self.reference = f"DEV-{stamp}-{uuid.uuid4().hex[:4].upper()}"
        super().save(*args, **kwargs)


class RequestNote(models.Model):
    """Historique horodaté des actions et changements de statut sur une demande."""

    contact_message = models.ForeignKey(
        ContactMessage,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="history_notes",
    )
    quote_request = models.ForeignKey(
        QuoteRequest,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="history_notes",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Auteur",
    )
    status_snapshot = models.CharField("Statut", max_length=20, choices=REQUEST_STATUS_CHOICES, blank=True)
    note = models.TextField("Note de suivi")
    created_at = models.DateTimeField("Date", auto_now_add=True)

    class Meta:
        verbose_name = "Entrée d'historique"
        verbose_name_plural = "Historique de suivi"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.created_at:%d/%m/%Y %H:%M} — {self.get_status_snapshot_display() or 'Note'}"
