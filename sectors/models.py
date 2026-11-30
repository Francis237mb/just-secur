"""Modèles des secteurs d'intervention JUST SECUR."""
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from core.models import DemoContentModel, OrderedModel, PublishableModel, SEOModel, TimeStampedModel
from core.utils.images import optimize_image_field, safe_upload_path, validate_uploaded_image


class Sector(TimeStampedModel, PublishableModel, OrderedModel, SEOModel, DemoContentModel):
    """Secteur d'activité pris en charge par JUST SECUR."""

    name = models.CharField("Nom du secteur", max_length=140)
    slug = models.SlugField("Slug URL", max_length=160, unique=True, blank=True)
    short_description = models.CharField("Accroche courte", max_length=260)
    description = models.TextField("Description complète et enjeux de sécurité")
    icon_name = models.CharField(
        "Icône Lucide",
        max_length=50,
        default="building-2",
        help_text="Ex. home, building-2, store, graduation-cap, utensils, landmark, factory, hard-hat.",
    )
    image = models.ImageField(
        "Image d'illustration",
        upload_to=safe_upload_path("sectors"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    image_alt = models.CharField("Texte alternatif de l'image", max_length=160, blank=True)
    recommended_services = models.ManyToManyField(
        "services.Service",
        blank=True,
        related_name="sectors",
        verbose_name="Services recommandés",
    )

    class Meta:
        verbose_name = "Secteur d'intervention"
        verbose_name_plural = "Secteurs d'intervention"
        ordering = ["display_order", "name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("sectors:detail", kwargs={"slug": self.slug})

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug = base
            idx = 1
            while Sector.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{idx}"
                idx += 1
            self.slug = slug
        if self.image and hasattr(self.image, "file"):
            optimize_image_field(self.image, max_width=1400, max_height=1000)
        if self.og_image and hasattr(self.og_image, "file"):
            optimize_image_field(self.og_image, max_width=1200, max_height=630)
        super().save(*args, **kwargs)
