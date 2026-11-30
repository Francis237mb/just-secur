"""Modèles des réalisations, catégories et galeries photo JUST SECUR."""
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from core.models import DemoContentModel, OrderedModel, PublishableModel, SEOModel, TimeStampedModel
from core.utils.images import optimize_image_field, safe_upload_path, validate_uploaded_image


class ProjectCategory(TimeStampedModel, PublishableModel, OrderedModel):
    """Catégorie de réalisation pour le filtrage du portfolio."""

    name = models.CharField("Nom de la catégorie", max_length=120)
    slug = models.SlugField("Slug URL", max_length=140, unique=True, blank=True)
    description = models.TextField("Description", blank=True)

    class Meta:
        verbose_name = "Catégorie de réalisation"
        verbose_name_plural = "Catégories de réalisations"
        ordering = ["display_order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug = base
            idx = 1
            while ProjectCategory.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{idx}"
                idx += 1
            self.slug = slug
        super().save(*args, **kwargs)


class Project(TimeStampedModel, PublishableModel, OrderedModel, SEOModel, DemoContentModel):
    """Réalisation ou chantier exécuté et documenté dans le portfolio."""

    title = models.CharField("Titre de la réalisation", max_length=180)
    slug = models.SlugField("Slug URL", max_length=200, unique=True, blank=True)
    category = models.ForeignKey(
        ProjectCategory,
        on_delete=models.PROTECT,
        related_name="projects",
        verbose_name="Catégorie",
    )
    service = models.ForeignKey(
        "services.Service",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="projects",
        verbose_name="Service principal associé",
    )
    prestation_type = models.CharField(
        "Type de prestation",
        max_length=160,
        help_text="Ex. Vidéosurveillance IP & contrôle d'accès biométrique.",
    )
    location = models.CharField(
        "Lieu d'intervention",
        max_length=140,
        blank=True,
        help_text="Ville, quartier ou type de site (ex. Site tertiaire).",
    )
    completion_date = models.DateField("Date de réalisation", null=True, blank=True)
    short_summary = models.CharField("Résumé court", max_length=260, blank=True)
    description = models.TextField("Description détaillée du projet et de l'installation")
    main_image = models.ImageField(
        "Image principale",
        upload_to=safe_upload_path("projects"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
        help_text="Photo de couverture affichée dans la grille des réalisations.",
    )
    main_image_alt = models.CharField("Texte alternatif image principale", max_length=160, blank=True)
    is_featured = models.BooleanField(
        "Mettre en avant sur l'accueil",
        default=False,
        help_text="Cochez pour afficher cette réalisation sur la page d'accueil.",
    )

    class Meta:
        verbose_name = "Réalisation"
        verbose_name_plural = "Réalisations"
        ordering = ["display_order", "-completion_date", "-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("projects:detail", kwargs={"slug": self.slug})

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)
            slug = base
            idx = 1
            while Project.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{idx}"
                idx += 1
            self.slug = slug
        if self.main_image and hasattr(self.main_image, "file"):
            optimize_image_field(self.main_image, max_width=1600, max_height=1200)
        if self.og_image and hasattr(self.og_image, "file"):
            optimize_image_field(self.og_image, max_width=1200, max_height=630)
        super().save(*args, **kwargs)


class ProjectImage(TimeStampedModel, OrderedModel):
    """Photo complémentaire de la galerie d'une réalisation."""

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="gallery_images",
        verbose_name="Réalisation",
    )
    image = models.ImageField(
        "Photographie",
        upload_to=safe_upload_path("projects/gallery"),
        validators=[validate_uploaded_image],
    )
    caption = models.CharField("Légende", max_length=200, blank=True)

    class Meta:
        verbose_name = "Image de galerie"
        verbose_name_plural = "Images de galerie"
        ordering = ["display_order", "id"]

    def __str__(self):
        return self.caption or f"Photo #{self.pk} — {self.project.title}"

    def save(self, *args, **kwargs):
        if self.image and hasattr(self.image, "file"):
            optimize_image_field(self.image, max_width=1600, max_height=1200)
        super().save(*args, **kwargs)
