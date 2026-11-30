"""Modèles de la FAQ administrable par catégories JUST SECUR."""
from django.db import models
from django.utils.text import slugify

from core.models import DemoContentModel, OrderedModel, PublishableModel, TimeStampedModel


class FAQCategory(TimeStampedModel, PublishableModel, OrderedModel):
    """Catégorie de questions fréquentes."""

    name = models.CharField("Nom de la catégorie", max_length=120)
    slug = models.SlugField("Slug URL", max_length=140, unique=True, blank=True)

    class Meta:
        verbose_name = "Catégorie FAQ"
        verbose_name_plural = "Catégories FAQ"
        ordering = ["display_order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug = base
            idx = 1
            while FAQCategory.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{idx}"
                idx += 1
            self.slug = slug
        super().save(*args, **kwargs)


class FAQItem(TimeStampedModel, PublishableModel, OrderedModel, DemoContentModel):
    """Question fréquente avec réponse et lien optionnel vers un service."""

    category = models.ForeignKey(
        FAQCategory,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Catégorie",
    )
    related_service = models.ForeignKey(
        "services.Service",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="faq_items",
        verbose_name="Service associé (optionnel)",
        help_text="Si renseigné, cette question s'affichera également sur la page de détail du service.",
    )
    question = models.CharField("Question", max_length=255)
    answer = models.TextField("Réponse")

    class Meta:
        verbose_name = "Question fréquente"
        verbose_name_plural = "Questions fréquentes"
        ordering = ["display_order", "id"]

    def __str__(self):
        return self.question
