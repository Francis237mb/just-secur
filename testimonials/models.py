"""Modèles des témoignages clients JUST SECUR."""
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from core.models import DemoContentModel, OrderedModel, PublishableModel, TimeStampedModel
from core.utils.images import optimize_image_field, safe_upload_path, validate_uploaded_image


class Testimonial(TimeStampedModel, PublishableModel, OrderedModel, DemoContentModel):
    """Témoignage client vérifié (ou exemple de démonstration clairement marqué)."""

    client_name = models.CharField("Nom du client", max_length=120)
    role_or_company = models.CharField("Fonction ou entreprise", max_length=140, blank=True)
    content = models.TextField("Témoignage")
    photo = models.ImageField(
        "Photo (optionnelle)",
        upload_to=safe_upload_path("testimonials"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    rating = models.PositiveSmallIntegerField(
        "Note (sur 5, optionnelle)",
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )

    class Meta:
        verbose_name = "Témoignage client"
        verbose_name_plural = "Témoignages clients"
        ordering = ["display_order", "-created_at"]

    def __str__(self):
        prefix = "[DÉMO] " if self.is_demo else ""
        return f"{prefix}{self.client_name}"

    def save(self, *args, **kwargs):
        if self.photo and hasattr(self.photo, "file"):
            optimize_image_field(self.photo, max_width=400, max_height=400)
        super().save(*args, **kwargs)
