"""Modèles centraux, abstraits et configuration globale de JUST SECUR."""
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

from core.utils.images import optimize_image_field, safe_upload_path, validate_uploaded_image

HEX_COLOR_VALIDATOR = RegexValidator(
    regex=r"^#[0-9A-Fa-f]{6}$",
    message="Veuillez saisir un code couleur hexadécimal valide (ex. #096199).",
)


class TimeStampedModel(models.Model):
    """Ajoute les dates de création et de mise à jour automatiques."""

    created_at = models.DateTimeField("Date de création", auto_now_add=True)
    updated_at = models.DateTimeField("Dernière modification", auto_now=True)

    class Meta:
        abstract = True


class PublishableModel(models.Model):
    """Ajoute le statut de publication et la date de publication."""

    is_published = models.BooleanField(
        "Publié",
        default=True,
        help_text="Décochez pour masquer cet élément du site public sans le supprimer.",
    )
    published_at = models.DateTimeField(
        "Date de publication",
        null=True,
        blank=True,
        help_text="Renseignée automatiquement lors de la première publication.",
    )

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.is_published and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)


class OrderedModel(models.Model):
    """Ajoute un champ d'ordre d'affichage croissant."""

    display_order = models.PositiveIntegerField(
        "Ordre d'affichage",
        default=0,
        help_text="Plus le nombre est petit, plus l'élément apparaît en premier.",
    )

    class Meta:
        abstract = True


class SEOModel(models.Model):
    """Champs de référencement naturel et Open Graph."""

    meta_title = models.CharField(
        "Titre SEO (balise title)",
        max_length=70,
        blank=True,
        help_text="Idéalement entre 50 et 65 caractères. Laissez vide pour utiliser le titre par défaut.",
    )
    meta_description = models.CharField(
        "Méta-description SEO",
        max_length=160,
        blank=True,
        help_text="Idéalement entre 120 et 155 caractères pour les résultats de recherche.",
    )
    og_image = models.ImageField(
        "Image de partage (Open Graph)",
        upload_to=safe_upload_path("seo"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
        help_text="Image affichée lors du partage sur les réseaux sociaux (1200x630 px recommandé).",
    )

    class Meta:
        abstract = True


class DemoContentModel(models.Model):
    """Marqueur interne identifiant les données de démonstration."""

    is_demo = models.BooleanField(
        "Contenu de démonstration",
        default=False,
        help_text="Indicateur interne : identifie un élément fictif/exemple pouvant être supprimé en un clic.",
    )

    class Meta:
        abstract = True


class SiteSettings(TimeStampedModel):
    """Configuration globale singleton du site JUST SECUR."""

    MAP_PROVIDER_CHOICES = [
        ("osm", "OpenStreetMap"),
        ("google", "Google Maps"),
        ("custom", "URL d'intégration personnalisée"),
    ]

    company_name = models.CharField("Nom de l'entreprise", max_length=120, default="JUST SECUR")
    slogan = models.CharField(
        "Slogan principal",
        max_length=255,
        default="Votre sécurité, notre priorité. Des solutions intelligentes pour votre tranquillité.",
    )
    short_description = models.TextField(
        "Présentation courte (pied de page)",
        blank=True,
        default=(
            "Solutions de sécurité électronique, protection des biens et des personnes, "
            "installations électriques et infrastructures technologiques."
        ),
    )

    # Identité visuelle
    logo = models.ImageField(
        "Logo principal",
        upload_to=safe_upload_path("branding"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
        help_text="Format PNG, JPG ou WebP haute netteté.",
    )
    footer_logo = models.ImageField(
        "Logo pied de page (optionnel)",
        upload_to=safe_upload_path("branding"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
        help_text="Optionnel : variante claire pour le pied de page sombre.",
    )
    favicon = models.ImageField(
        "Favicon",
        upload_to=safe_upload_path("branding"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
        help_text="Icône carrée affichée dans l'onglet du navigateur (ex. 64x64 px).",
    )
    primary_color = models.CharField(
        "Couleur primaire",
        max_length=7,
        default="#096199",
        validators=[HEX_COLOR_VALIDATOR],
    )
    accent_color = models.CharField(
        "Couleur d'accentuation",
        max_length=7,
        default="#F9A91D",
        validators=[HEX_COLOR_VALIDATOR],
    )

    # Coordonnées (vides par défaut — jamais inventées)
    phone_primary = models.CharField(
        "Téléphone principal",
        max_length=40,
        blank=True,
        help_text="Laissez vide tant que le numéro définitif n'est pas confirmé.",
    )
    phone_secondary = models.CharField("Téléphone secondaire", max_length=40, blank=True)
    email = models.EmailField(
        "Adresse e-mail de contact",
        blank=True,
        help_text="Affichée sur le site et utilisée comme adresse de réponse.",
    )
    notification_email = models.EmailField(
        "E-mail de réception des alertes",
        blank=True,
        help_text="Adresse interne recevant les notifications de nouveaux messages et devis.",
    )
    address = models.CharField("Adresse physique", max_length=255, blank=True)
    postal_code = models.CharField("Code postal", max_length=30, blank=True)
    city = models.CharField("Ville", max_length=100, blank=True)
    country = models.CharField("Pays", max_length=100, blank=True)
    opening_hours = models.TextField(
        "Horaires d'ouverture",
        blank=True,
        help_text="Une ligne par plage horaire (ex. Lundi - Vendredi : 08h00 - 18h00).",
    )

    # WhatsApp
    whatsapp_number = models.CharField(
        "Numéro WhatsApp",
        max_length=30,
        blank=True,
        help_text="Format international sans '+' ni espaces (ex. 33612345678). Bouton masqué si vide.",
    )
    whatsapp_default_message = models.CharField(
        "Message WhatsApp pré-rempli",
        max_length=255,
        blank=True,
        default="Bonjour JUST SECUR, je souhaite obtenir des renseignements ou un devis.",
    )

    # Carte
    map_provider = models.CharField(
        "Fournisseur de carte",
        max_length=20,
        choices=MAP_PROVIDER_CHOICES,
        default="osm",
    )
    map_embed_url = models.URLField(
        "URL d'intégration de carte",
        max_length=600,
        blank=True,
        help_text="Lien iframe Google Maps ou OpenStreetMap. La carte reste masquée si aucun champ n'est rempli.",
    )
    latitude = models.DecimalField(
        "Latitude",
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        help_text="Coordonnée GPS décimale pour générer automatiquement une carte OpenStreetMap.",
    )
    longitude = models.DecimalField(
        "Longitude",
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )

    # Réseaux sociaux (masqués si vides)
    facebook_url = models.URLField("Page Facebook", blank=True)
    linkedin_url = models.URLField("Page LinkedIn", blank=True)
    instagram_url = models.URLField("Compte Instagram", blank=True)
    youtube_url = models.URLField("Chaîne YouTube", blank=True)
    x_url = models.URLField("Compte X (Twitter)", blank=True)

    # Appel à l'action global & options
    cta_title = models.CharField(
        "Titre de l'appel à l'action final",
        max_length=160,
        default="Un projet de sécurisation ou d'installation technique ?",
    )
    cta_text = models.TextField(
        "Texte de l'appel à l'action final",
        default="Échangez avec nos équipes techniques pour obtenir une étude adaptée à votre site et un devis détaillé.",
    )
    cta_button_label = models.CharField(
        "Libellé du bouton d'action final",
        max_length=60,
        default="Demander un devis gratuit",
    )
    demo_mode = models.BooleanField(
        "Mode démonstration (témoignages d'exemple)",
        default=False,
        help_text="Si activé et qu'aucun témoignage réel n'existe, affiche des emplacements d'exemple clairement identifiés.",
    )

    # SEO par défaut
    default_meta_title = models.CharField(
        "Titre SEO par défaut",
        max_length=70,
        default="JUST SECUR | Sécurité électronique, électricité & réseaux",
    )
    default_meta_description = models.CharField(
        "Méta-description SEO par défaut",
        max_length=160,
        default="JUST SECUR conçoit, installe et maintient vos systèmes de vidéosurveillance, contrôle d'accès, sécurité incendie, électricité et réseaux.",
    )
    default_og_image = models.ImageField(
        "Image Open Graph par défaut",
        upload_to=safe_upload_path("seo"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    footer_legal_notice = models.CharField(
        "Mention courte pied de page",
        max_length=255,
        blank=True,
        default="Tous droits réservés.",
    )

    class Meta:
        verbose_name = "Paramètres généraux du site"
        verbose_name_plural = "Paramètres généraux du site"

    def __str__(self):
        return f"Configuration — {self.company_name}"

    def clean(self):
        if self.whatsapp_number:
            cleaned = "".join(ch for ch in self.whatsapp_number if ch.isdigit())
            if len(cleaned) < 8:
                raise ValidationError({"whatsapp_number": "Le numéro WhatsApp doit contenir au moins 8 chiffres."})
            self.whatsapp_number = cleaned

    def save(self, *args, **kwargs):
        self.pk = 1
        if self.logo and hasattr(self.logo, "file"):
            optimize_image_field(self.logo, max_width=700, max_height=320, convert_to_webp=False)
        if self.footer_logo and hasattr(self.footer_logo, "file"):
            optimize_image_field(self.footer_logo, max_width=700, max_height=320, convert_to_webp=False)
        if self.favicon and hasattr(self.favicon, "file"):
            optimize_image_field(self.favicon, max_width=128, max_height=128, convert_to_webp=False)
        if self.default_og_image and hasattr(self.default_og_image, "file"):
            optimize_image_field(self.default_og_image, max_width=1200, max_height=630)
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def full_address(self):
        parts = [p for p in [self.address, self.postal_code, self.city, self.country] if p]
        return ", ".join(parts)

    @property
    def has_contact_details(self):
        return any([self.phone_primary, self.phone_secondary, self.email, self.full_address, self.opening_hours])

    @property
    def has_social_links(self):
        return any([self.facebook_url, self.linkedin_url, self.instagram_url, self.youtube_url, self.x_url])

    @property
    def social_links(self):
        links = [
            ("Facebook", "facebook", self.facebook_url),
            ("LinkedIn", "linkedin", self.linkedin_url),
            ("Instagram", "instagram", self.instagram_url),
            ("YouTube", "youtube", self.youtube_url),
            ("X", "twitter", self.x_url),
        ]
        return [(name, icon, url) for name, icon, url in links if url]

    @property
    def resolved_map_embed_url(self):
        if self.map_embed_url:
            return self.map_embed_url
        if self.latitude is not None and self.longitude is not None:
            lat = float(self.latitude)
            lon = float(self.longitude)
            delta = 0.008
            return (
                f"https://www.openstreetmap.org/export/embed.html?"
                f"bbox={lon - delta}%2C{lat - delta}%2C{lon + delta}%2C{lat + delta}"
                f"&layer=mapnik&marker={lat}%2C{lon}"
            )
        return ""


class HeroBanner(TimeStampedModel, PublishableModel, OrderedModel, DemoContentModel):
    """Visuel et message principal (Hero) de la page d'accueil."""

    eyebrow = models.CharField(
        "Surtitre",
        max_length=120,
        blank=True,
        default="Ingénierie & Sécurité Électronique",
    )
    title = models.CharField("Titre principal", max_length=180)
    subtitle = models.TextField("Texte d'introduction")
    primary_cta_label = models.CharField("Bouton principal", max_length=60, default="Découvrir nos services")
    secondary_cta_label = models.CharField("Bouton secondaire", max_length=60, default="Demander un devis")
    image = models.ImageField(
        "Photographie Hero",
        upload_to=safe_upload_path("banners"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
        help_text="Format paysage haute qualité (1600x900 px recommandé).",
    )
    image_alt = models.CharField("Texte alternatif de l'image", max_length=160, blank=True)

    class Meta:
        verbose_name = "Bannière Hero (Accueil)"
        verbose_name_plural = "Bannières Hero (Accueil)"
        ordering = ["display_order", "-created_at"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.image and hasattr(self.image, "file"):
            optimize_image_field(self.image, max_width=1920, max_height=1080)
        super().save(*args, **kwargs)


class PageConfiguration(TimeStampedModel, SEOModel, DemoContentModel):
    """Contenus et métadonnées SEO administrables pour chaque page du site."""

    PAGE_CHOICES = [
        ("home", "Accueil"),
        ("about", "À propos"),
        ("services", "Nos services"),
        ("projects", "Nos réalisations"),
        ("sectors", "Secteurs d'intervention"),
        ("contact", "Contact"),
        ("quote", "Demande de devis"),
        ("faq", "Questions fréquentes (FAQ)"),
        ("legal", "Mentions légales"),
        ("privacy", "Politique de confidentialité"),
    ]

    page_key = models.CharField("Page concernée", max_length=30, choices=PAGE_CHOICES, unique=True)
    eyebrow = models.CharField("Surtitre", max_length=120, blank=True)
    title = models.CharField("Titre de la page", max_length=160)
    subtitle = models.TextField("Sous-titre / accroche", blank=True)
    intro_text = models.TextField("Texte d'introduction", blank=True)
    body = models.TextField(
        "Contenu détaillé",
        blank=True,
        help_text="Utilisé notamment pour les pages Mentions légales et Politique de confidentialité (paragraphes séparés par ligne vide).",
    )
    banner_image = models.ImageField(
        "Image d'en-tête / bannière",
        upload_to=safe_upload_path("pages"),
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    banner_alt = models.CharField("Texte alternatif bannière", max_length=160, blank=True)
    is_published = models.BooleanField("Page active", default=True)

    class Meta:
        verbose_name = "Contenu & SEO d'une page"
        verbose_name_plural = "Contenus & SEO des pages"
        ordering = ["page_key"]

    def __str__(self):
        return f"{self.get_page_key_display()} — {self.title}"

    def save(self, *args, **kwargs):
        if self.banner_image and hasattr(self.banner_image, "file"):
            optimize_image_field(self.banner_image, max_width=1600, max_height=900)
        if self.og_image and hasattr(self.og_image, "file"):
            optimize_image_field(self.og_image, max_width=1200, max_height=630)
        super().save(*args, **kwargs)


class WhyChooseUsItem(TimeStampedModel, PublishableModel, OrderedModel, DemoContentModel):
    """Atout présenté dans la section 'Pourquoi choisir JUST SECUR'."""

    title = models.CharField("Titre de l'atout", max_length=120)
    description = models.TextField("Description")
    icon_name = models.CharField(
        "Icône Lucide",
        max_length=50,
        default="shield-check",
        help_text="Nom d'icône Lucide (ex. shield-check, cpu, clock, wrench, award, lock).",
    )

    class Meta:
        verbose_name = "Atout (Pourquoi nous choisir)"
        verbose_name_plural = "Atouts (Pourquoi nous choisir)"
        ordering = ["display_order", "id"]

    def __str__(self):
        return self.title


class KeyFigure(TimeStampedModel, PublishableModel, OrderedModel):
    """Chiffre clé administrable — la section est masquée si aucun élément n'est publié."""

    value = models.CharField(
        "Valeur affichée",
        max_length=40,
        help_text="Renseigner uniquement un chiffre vérifié et réel. Laisser vide pour masquer.",
    )
    label = models.CharField("Libellé", max_length=120)
    icon_name = models.CharField("Icône Lucide", max_length=50, default="check-circle")

    class Meta:
        verbose_name = "Chiffre clé"
        verbose_name_plural = "Chiffres clés"
        ordering = ["display_order", "id"]

    def __str__(self):
        return f"{self.value} — {self.label}"


class LoginAttempt(models.Model):
    """Journalise et limite les tentatives de connexion échouées à l'administration."""

    ip_address = models.GenericIPAddressField("Adresse IP")
    username = models.CharField("Identifiant saisi", max_length=150, blank=True)
    attempts = models.PositiveIntegerField("Tentatives", default=0)
    locked_until = models.DateTimeField("Bloqué jusqu'à", null=True, blank=True)
    last_attempt_at = models.DateTimeField("Dernière tentative", auto_now=True)

    class Meta:
        verbose_name = "Tentative de connexion"
        verbose_name_plural = "Tentatives de connexion (sécurité)"
        unique_together = ("ip_address", "username")
        ordering = ["-last_attempt_at"]

    def __str__(self):
        return f"{self.ip_address} ({self.username or 'anonyme'}) : {self.attempts}"
