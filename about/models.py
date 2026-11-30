"""Modèles de la page À propos, méthode de travail et équipe JUST SECUR."""
from django.db import models

from core.models import OrderedModel, PublishableModel, TimeStampedModel
from core.utils.images import optimize_image_field, safe_upload_path, validate_uploaded_image


class AboutProfile(TimeStampedModel):
    """Contenu éditorial singleton de la page À propos."""

    intro_title = models.CharField(
        "Titre de présentation",
        max_length=160,
        default="Votre partenaire de confiance en sécurité électronique et ingénierie technique",
    )
    intro_text = models.TextField(
        "Présentation générale",
        default=(
            "JUST SECUR accompagne les particuliers, entreprises, commerces, administrations et industries "
            "dans la conception, l'installation et la maintenance de leurs systèmes de sécurité électronique, "
            "installations électriques et infrastructures réseau."
        ),
    )
    image = models.ImageField(
        "Image de présentation",
        upload_to=safe_upload_path("about"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    image_alt = models.CharField("Texte alternatif de l'image", max_length=160, blank=True)

    history_title = models.CharField("Titre Histoire", max_length=120, default="Notre histoire")
    history_text = models.TextField(
        "Notre histoire",
        blank=True,
        default=(
            "Née de la volonté de réunir sous un même interlocuteur les métiers critiques de la sûreté "
            "électronique, de l'électricité et des réseaux, JUST SECUR place l'exigence technique et la "
            "fiabilité des installations au cœur de chaque intervention."
        ),
    )

    mission_title = models.CharField("Titre Mission", max_length=120, default="Notre mission")
    mission_text = models.TextField(
        "Notre mission",
        default=(
            "Protéger durablement les personnes, les biens et la continuité d'activité grâce à des "
            "équipements éprouvés, une installation soignée et un suivi technique réactif."
        ),
    )

    vision_title = models.CharField("Titre Vision", max_length=120, default="Notre vision")
    vision_text = models.TextField(
        "Notre vision",
        default=(
            "Faire de la sécurité intelligente et de l'infrastructure connectée des leviers simples, "
            "accessibles et fiables pour chaque bâtiment, résidentiel comme professionnel."
        ),
    )

    values_title = models.CharField("Titre Valeurs", max_length=120, default="Nos valeurs")
    values_text = models.TextField(
        "Nos valeurs",
        default="Rigueur d'exécution, transparence dans le conseil, respect des normes et discrétion sur site.",
    )

    commitments_title = models.CharField("Titre Engagements", max_length=120, default="Nos engagements clients")
    commitments_text = models.TextField(
        "Nos engagements clients",
        default=(
            "Étude technique préalable, devis clair et détaillé, matériel conforme et garanti, "
            "mise en service accompagnée d'une prise en main complète et disponibilité pour la maintenance."
        ),
    )

    expertise_title = models.CharField("Titre Savoir-faire", max_length=120, default="Expertise & savoir-faire")
    expertise_text = models.TextField(
        "Expertise & savoir-faire",
        default=(
            "Nos équipes interviennent sur l'ensemble du cycle de vie de vos équipements : audit de "
            "vulnérabilité, dimensionnement, câblage, paramétrage, intégration applicative et maintenance préventive."
        ),
    )

    class Meta:
        verbose_name = "Contenu À propos"
        verbose_name_plural = "Contenu À propos"

    def __str__(self):
        return "Profil À propos — JUST SECUR"

    def save(self, *args, **kwargs):
        self.pk = 1
        if self.image and hasattr(self.image, "file"):
            optimize_image_field(self.image, max_width=1400, max_height=1000)
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class WorkMethodStep(TimeStampedModel, PublishableModel, OrderedModel):
    """Étape de la méthode de travail JUST SECUR (Audit, Étude, Devis, Installation, Formation, Suivi)."""

    step_number = models.PositiveSmallIntegerField("Numéro d'étape", default=1)
    title = models.CharField("Titre de l'étape", max_length=120)
    description = models.TextField("Description")
    icon_name = models.CharField("Icône Lucide", max_length=50, default="clipboard-check")

    class Meta:
        verbose_name = "Étape de méthode de travail"
        verbose_name_plural = "Méthode de travail (étapes)"
        ordering = ["display_order", "step_number"]

    def __str__(self):
        return f"{self.step_number:02d}. {self.title}"


class TeamMember(TimeStampedModel, PublishableModel, OrderedModel):
    """Membre de l'équipe administrable (section masquée si aucun membre publié)."""

    full_name = models.CharField("Nom complet", max_length=120)
    role = models.CharField("Fonction / Poste", max_length=120)
    bio = models.TextField("Présentation courte", blank=True)
    photo = models.ImageField(
        "Photo",
        upload_to=safe_upload_path("team"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    photo_alt = models.CharField("Texte alternatif photo", max_length=160, blank=True)
    email = models.EmailField("E-mail professionnel", blank=True)
    phone = models.CharField("Téléphone", max_length=40, blank=True)

    class Meta:
        verbose_name = "Membre de l'équipe"
        verbose_name_plural = "Membres de l'équipe"
        ordering = ["display_order", "full_name"]

    def __str__(self):
        return f"{self.full_name} — {self.role}"

    def save(self, *args, **kwargs):
        if self.photo and hasattr(self.photo, "file"):
            optimize_image_field(self.photo, max_width=800, max_height=800)
        super().save(*args, **kwargs)
