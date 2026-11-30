"""Modèles des services, avantages et prestations JUST SECUR."""
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from core.models import DemoContentModel, OrderedModel, PublishableModel, SEOModel, TimeStampedModel
from core.utils.images import optimize_image_field, safe_upload_path, validate_uploaded_image


class Service(TimeStampedModel, PublishableModel, OrderedModel, SEOModel, DemoContentModel):
    """Domaine d'intervention et service proposé par JUST SECUR."""

    name = models.CharField("Nom du service", max_length=140)
    slug = models.SlugField("Slug URL", max_length=160, unique=True, blank=True)
    short_description = models.CharField(
        "Description courte",
        max_length=260,
        help_text="Affichée sur les cartes de la page d'accueil et du catalogue.",
    )
    detailed_description = models.TextField(
        "Description détaillée",
        help_text="Présentée sur la page dédiée du service (paragraphes séparés par ligne vide).",
    )
    icon_name = models.CharField(
        "Icône Lucide",
        max_length=50,
        default="shield",
        help_text="Ex. camera, key-round, flame, zap, network, bell-ring, cpu, wrench, battery-charging.",
    )
    image = models.ImageField(
        "Image d'illustration",
        upload_to=safe_upload_path("services"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    image_alt = models.CharField("Texte alternatif de l'image", max_length=160, blank=True)
    is_featured = models.BooleanField(
        "Mettre en avant sur l'accueil",
        default=True,
        help_text="Affiche ce service dans la grille principale de la page d'accueil.",
    )

    class Meta:
        verbose_name = "Service"
        verbose_name_plural = "Services"
        ordering = ["display_order", "name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("services:detail", kwargs={"slug": self.slug})

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug = base
            idx = 1
            while Service.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{idx}"
                idx += 1
            self.slug = slug
        if self.image and hasattr(self.image, "file"):
            optimize_image_field(self.image, max_width=1400, max_height=1000)
        if self.og_image and hasattr(self.og_image, "file"):
            optimize_image_field(self.og_image, max_width=1200, max_height=630)
        super().save(*args, **kwargs)


class ServiceBenefit(OrderedModel):
    """Avantage clé associé à un service."""

    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="benefits", verbose_name="Service")
    title = models.CharField("Avantage", max_length=140)
    description = models.TextField("Précision", blank=True)

    class Meta:
        verbose_name = "Avantage du service"
        verbose_name_plural = "Avantages du service"
        ordering = ["display_order", "id"]

    def __str__(self):
        return self.title


class ServiceOffering(OrderedModel):
    """Prestation technique incluse dans un service."""

    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="offerings", verbose_name="Service")
    title = models.CharField("Prestation", max_length=160)
    description = models.TextField("Détails techniques", blank=True)

    class Meta:
        verbose_name = "Prestation proposée"
        verbose_name_plural = "Prestations proposées"
        ordering = ["display_order", "id"]

    def __str__(self):
        return self.title
