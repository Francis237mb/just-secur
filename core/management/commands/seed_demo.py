"""Commande d'initialisation des données de base et de démonstration JUST SECUR."""
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import Group, Permission
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone
from PIL import Image

from about.models import AboutProfile, WorkMethodStep
from core.models import HeroBanner, PageConfiguration, SiteSettings, WhyChooseUsItem
from faq.models import FAQCategory, FAQItem
from projects.models import Project, ProjectCategory, ProjectImage
from sectors.models import Sector
from services.models import Service, ServiceBenefit, ServiceOffering
from testimonials.models import Testimonial


def attach_stock_image(instance, field_name: str, stock_key: str):
    """Attache une image WebP de démonstration depuis media/demo_stock/ si le champ est vide."""
    field = getattr(instance, field_name, None)
    if field:
        return
    stock_path = Path(settings.MEDIA_ROOT) / "demo_stock" / f"{stock_key}.webp"
    if stock_path.exists():
        getattr(instance, field_name).save(f"{stock_key}.webp", ContentFile(stock_path.read_bytes()), save=False)


def prepare_logo_and_favicon(source_path: Path):
    """Prépare le logo détouré proprement et un favicon carré à partir du logo officiel."""
    if not source_path.exists():
        return None, None

    img = Image.open(source_path).convert("RGBA")
    datas = img.getdata()
    new_data = []
    # Rendre transparent le fond neutre très clair (#F2F2F2 et plus) pour intégration nette
    for r, g, b, a in datas:
        if r >= 238 and g >= 238 and b >= 238:
            new_data.append((255, 255, 255, 0))
        elif r >= 225 and g >= 225 and b >= 225 and max(r, g, b) - min(r, g, b) < 12:
            alpha = max(0, int(255 - ((r + g + b) / 3 - 225) * 18))
            new_data.append((r, g, b, alpha))
        else:
            new_data.append((r, g, b, a))
    img.putdata(new_data)

    # Logo principal recadré
    bbox = img.getbbox()
    logo_img = img.crop(bbox) if bbox else img
    logo_buf = BytesIO()
    logo_img.save(logo_buf, format="PNG", optimize=True)
    logo_buf.seek(0)

    # Favicon : uniquement l'emblème supérieur (sans le texte JUST SECUR) centré dans un carré
    w, h = logo_img.size
    emblem = logo_img.crop((0, 0, w, int(h * 0.74)))
    eb = emblem.getbbox()
    if eb:
        emblem = emblem.crop(eb)
    ew, eh = emblem.size
    side = max(ew, eh) + 16
    fav_canvas = Image.new("RGBA", (side, side), (255, 255, 255, 0))
    fav_canvas.paste(emblem, ((side - ew) // 2, (side - eh) // 2), emblem)
    fav_canvas = fav_canvas.resize((64, 64), Image.Resampling.LANCZOS)
    fav_buf = BytesIO()
    fav_canvas.save(fav_buf, format="PNG", optimize=True)
    fav_buf.seek(0)

    return ContentFile(logo_buf.read(), name="just-secur-logo.png"), ContentFile(fav_buf.read(), name="just-secur-favicon.png")


def setup_permission_groups():
    """Crée les 3 groupes d'administration préconfigurés."""
    admin_group, _ = Group.objects.get_or_create(name="Administrateur")
    editor_group, _ = Group.objects.get_or_create(name="Éditeur de contenu")
    sales_group, _ = Group.objects.get_or_create(name="Commercial")

    all_app_labels = ["core", "about", "services", "sectors", "projects", "contacts", "testimonials", "faq"]
    admin_perms = Permission.objects.filter(content_type__app_label__in=all_app_labels)
    admin_group.permissions.set(admin_perms)

    editor_apps = ["about", "services", "sectors", "projects", "testimonials", "faq"]
    editor_perms = Permission.objects.filter(content_type__app_label__in=editor_apps) | Permission.objects.filter(
        content_type__app_label="core",
        content_type__model__in=["sitesettings", "herobanner", "pageconfiguration", "whychooseusitem", "keyfigure"],
    )
    editor_group.permissions.set(editor_perms)

    sales_perms = Permission.objects.filter(content_type__app_label="contacts")
    sales_group.permissions.set(sales_perms)


class Command(BaseCommand):
    help = "Initialise la configuration, les services de base, les groupes et les données de démonstration."

    def add_arguments(self, parser):
        parser.add_argument(
            "--logo-path",
            type=str,
            default="",
            help="Chemin vers le fichier logo officiel à importer dans SiteSettings.",
        )

    def handle(self, *args, **options):
        self.stdout.write("Initialisation de JUST SECUR...")
        setup_permission_groups()

        # 1. Paramètres généraux (sans aucune coordonnée fictive)
        site_settings = SiteSettings.load()
        logo_path_str = options.get("logo_path") or ""
        candidate_paths = [
            Path(logo_path_str) if logo_path_str else None,
            Path(settings.BASE_DIR) / "media" / "branding" / "official-logo-source.jpg",
        ]
        for path in candidate_paths:
            if path and path.exists() and not site_settings.logo:
                logo_file, fav_file = prepare_logo_and_favicon(path)
                if logo_file:
                    site_settings.logo.save("just-secur-logo.png", logo_file, save=False)
                if fav_file:
                    site_settings.favicon.save("just-secur-favicon.png", fav_file, save=False)
                site_settings.save()
                break

        # 2. Pages & textes administrables
        pages_data = [
            (
                "home",
                "Sécurité Électronique & Ingénierie Technique",
                "JUST SECUR — Votre sécurité, notre priorité",
                "Protection des biens et des personnes, installations électriques et infrastructures technologiques.",
                "",
                "",
                "JUST SECUR | Sécurité électronique, électricité & réseaux",
                "Solutions de vidéosurveillance, contrôle d'accès, sécurité incendie, électricité et réseaux pour particuliers et professionnels.",
            ),
            (
                "about",
                "À propos de JUST SECUR",
                "Une expertise technique dédiée à votre sérénité",
                "Rigueur d'ingénierie, équipements fiables et accompagnement durable pour vos bâtiments.",
                "",
                "",
                "À propos | JUST SECUR",
                "Découvrez l'histoire, la mission, les valeurs et la méthode de travail de JUST SECUR.",
            ),
            (
                "services",
                "Domaines d'intervention",
                "Des solutions complètes de sécurité et d'infrastructure",
                "Chaque installation est étudiée sur mesure selon les contraintes de votre site et vos exigences d'exploitation.",
                "",
                "",
                "Nos services | JUST SECUR",
                "Vidéosurveillance, contrôle d'accès, sécurité incendie, électricité, réseaux, alarmes, domotique et maintenance.",
            ),
            (
                "projects",
                "Portfolio & Chantiers",
                "Nos réalisations techniques",
                "Aperçu des déploiements en sécurité électronique, réseaux, électricité et automatisation.",
                "",
                "",
                "Nos réalisations | JUST SECUR",
                "Parcourez nos réalisations en vidéosurveillance, contrôle d'accès, sécurité incendie, électricité et réseaux.",
            ),
            (
                "sectors",
                "Secteurs d'intervention",
                "Des architectures adaptées à chaque environnement",
                "Particuliers, entreprises, commerces, établissements scolaires, hôtellerie, administrations et sites industriels.",
                "",
                "",
                "Secteurs d'intervention | JUST SECUR",
                "Solutions de sécurité électronique et d'électricité adaptées à chaque secteur d'activité.",
            ),
            (
                "contact",
                "Échanger avec nos équipes",
                "Contactez JUST SECUR",
                "Besoin d'un renseignement technique, d'une intervention ou d'un rendez-vous sur site ?",
                "",
                "",
                "Contact | JUST SECUR",
                "Contactez JUST SECUR par formulaire ou via nos canaux directs pour toute demande d'information.",
            ),
            (
                "quote",
                "Étude personnalisée",
                "Demander un devis en ligne",
                "Décrivez votre projet en quelques étapes pour recevoir une proposition structurée et adaptée à votre site.",
                "",
                "",
                "Demander un devis | JUST SECUR",
                "Obtenez un devis personnalisé pour vos installations de sécurité, électricité, réseaux ou domotique.",
            ),
            (
                "faq",
                "Centre d'aide",
                "Questions fréquentes",
                "Retrouvez les réponses aux questions courantes sur nos équipements, installations et contrats de maintenance.",
                "",
                "",
                "FAQ — Questions fréquentes | JUST SECUR",
                "Réponses aux questions fréquentes sur la vidéosurveillance, le contrôle d'accès, l'électricité et la maintenance.",
            ),
            (
                "legal",
                "Informations réglementaires",
                "Mentions légales",
                "Informations légales relatives à l'éditeur du site JUST SECUR.",
                "",
                (
                    "1. Éditeur du site\n"
                    "Le présent site est édité par l'entreprise JUST SECUR.\n"
                    "[À compléter depuis l'administration : forme juridique, capital social, numéro d'immatriculation, adresse du siège social, téléphone et e-mail officiel, nom du directeur de publication.]\n\n"
                    "2. Hébergement\n"
                    "[À compléter depuis l'administration : nom, raison sociale et adresse de l'hébergeur du site.]\n\n"
                    "3. Propriété intellectuelle\n"
                    "L'ensemble des contenus (textes, visuels, logos, charte graphique) présents sur ce site est protégé par le droit de la propriété intellectuelle. Toute reproduction non autorisée est interdite.\n\n"
                    "4. Responsabilité\n"
                    "JUST SECUR s'efforce d'assurer l'exactitude des informations diffusées sur le site et se réserve le droit de les mettre à jour à tout moment."
                ),
                "Mentions légales | JUST SECUR",
                "Mentions légales du site officiel de JUST SECUR.",
            ),
            (
                "privacy",
                "Protection des données",
                "Politique de confidentialité",
                "Engagements de JUST SECUR concernant la collecte et le traitement de vos données personnelles.",
                "",
                (
                    "1. Données collectées\n"
                    "Les données saisies dans les formulaires de contact et de demande de devis (nom, e-mail, téléphone, description du besoin, pièces jointes) sont collectées uniquement pour traiter votre demande.\n\n"
                    "2. Finalité et conservation\n"
                    "Vos informations ne sont jamais vendues ni cédées à des tiers. Elles sont conservées pendant la durée nécessaire au suivi commercial et technique de votre dossier.\n\n"
                    "3. Sécurité des échanges\n"
                    "JUST SECUR met en œuvre des mesures techniques et organisationnelles destinées à préserver la confidentialité et l'intégrité des données transmises.\n\n"
                    "4. Vos droits\n"
                    "Vous disposez d'un droit d'accès, de rectification et de suppression de vos données personnelles.\n"
                    "[À compléter depuis l'administration : adresse e-mail ou postale dédiée à l'exercice de vos droits.]"
                ),
                "Politique de confidentialité | JUST SECUR",
                "Politique de protection des données personnelles du site JUST SECUR.",
            ),
        ]
        for key, eyebrow, title, subtitle, intro, body, mtitle, mdesc in pages_data:
            PageConfiguration.objects.get_or_create(
                page_key=key,
                defaults={
                    "eyebrow": eyebrow,
                    "title": title,
                    "subtitle": subtitle,
                    "intro_text": intro,
                    "body": body,
                    "meta_title": mtitle,
                    "meta_description": mdesc,
                    "is_published": True,
                },
            )

        # 3. Hero par défaut
        if not HeroBanner.objects.exists():
            hero = HeroBanner(
                eyebrow="Sécurité Électronique · Électricité · Réseaux",
                title="Votre sécurité, notre priorité. Des solutions intelligentes pour votre tranquillité.",
                subtitle=(
                    "JUST SECUR conçoit, installe et maintient des systèmes fiables de vidéosurveillance, "
                    "contrôle d'accès, détection incendie, installations électriques et infrastructures réseau "
                    "pour les particuliers, entreprises et institutions."
                ),
                primary_cta_label="Découvrir nos services",
                secondary_cta_label="Demander un devis",
                image_alt="Installation de sécurité électronique professionnelle JUST SECUR",
                is_published=True,
                display_order=1,
                is_demo=True,
            )
            attach_stock_image(hero, "image", "hero_security")
            hero.save()
        else:
            hero = HeroBanner.objects.first()
            if hero and not hero.image:
                attach_stock_image(hero, "image", "hero_security")
                hero.save()

        # 4. Atouts "Pourquoi nous choisir"
        why_data = [
            ("shield-check", "Solutions certifiées et durables", "Sélection rigoureuse d'équipements professionnels reconnus pour leur fiabilité et leur pérennité."),
            ("clipboard-check", "Étude technique sur mesure", "Chaque installation débute par une analyse précise des risques, des accès et de l'architecture du site."),
            ("cpu", "Intégration multi-métiers", "Un seul partenaire pour coordonner sécurité électronique, courant fort, courant faible et réseau."),
            ("wrench", "Installation propre et normée", "Câblage structuré, repérage rigoureux, réglages optimisés et mise en service documentée."),
            ("smartphone", "Pilotage et supervision à distance", "Accès sécurisé depuis smartphone, tablette ou poste de contrôle selon vos besoins d'exploitation."),
            ("life-buoy", "Maintenance et assistance réactive", "Suivi préventif, diagnostic rapide et accompagnement technique après mise en service."),
        ]
        if not WhyChooseUsItem.objects.exists():
            for idx, (icon, title, desc) in enumerate(why_data, start=1):
                WhyChooseUsItem.objects.create(
                    icon_name=icon,
                    title=title,
                    description=desc,
                    display_order=idx,
                    is_published=True,
                    is_demo=True,
                )

        # 5. À propos & méthode de travail
        about_profile = AboutProfile.load()
        if not about_profile.image:
            attach_stock_image(about_profile, "image", "about_team")
            about_profile.image_alt = "Équipe technique et supervision JUST SECUR"
            about_profile.save()
        steps_data = [
            (1, "search", "Audit sur site", "Analyse des vulnérabilités, des flux d'accès, de la couverture visuelle et des contraintes électriques."),
            (2, "drafting-compass", "Étude & architecture", "Dimensionnement du matériel, implantation des équipements et schéma de câblage adapté."),
            (3, "file-text", "Devis détaillé", "Proposition claire et transparente détaillant les équipements, prestations et délais d'exécution."),
            (4, "wrench", "Installation & câblage", "Pose soignée, raccordements sécurisés, paramétrage réseau et essais complets de fonctionnement."),
            (5, "graduation-cap", "Formation & prise en main", "Accompagnement des utilisateurs et administrateurs pour maîtriser l'exploitation au quotidien."),
            (6, "shield-alert", "Maintenance & suivi", "Contrôles périodiques, mises à jour, dépannage et assistance technique dans la durée."),
        ]
        if not WorkMethodStep.objects.exists():
            for num, icon, title, desc in steps_data:
                WorkMethodStep.objects.create(
                    step_number=num,
                    icon_name=icon,
                    title=title,
                    description=desc,
                    display_order=num,
                    is_published=True,
                )

        # 6. Catalogue complet des services
        services_seed = [
            {
                "name": "Vidéosurveillance et vidéoprotection",
                "slug": "videosurveillance-et-videoprotection",
                "icon": "camera",
                "short": "Caméras IP et analogiques haute définition, enregistreurs NVR/DVR et supervision sécurisée à distance sur smartphone.",
                "detail": (
                    "JUST SECUR déploie des systèmes de vidéosurveillance adaptés aux habitations, commerces, bureaux et sites industriels.\n\n"
                    "Nous étudions les angles de vue, la luminosité nocturne, les capacités de stockage et la sécurité d'accès aux flux vidéo afin de garantir des images exploitables à tout moment."
                ),
                "featured": True,
                "benefits": [
                    ("Surveillance en temps réel et en relecture", "Consultation fluide depuis smartphone, tablette ou poste local."),
                    ("Couverture adaptée jour et nuit", "Caméras infrarouges, dômes anti-vandalisme et optiques grand angle ou longue portée."),
                    ("Stockage fiable et dimensionné", "Configuration NVR/DVR avec rétention maîtrisée et alertes d'état."),
                ],
                "offerings": [
                    ("Caméras IP haute définition & PoE", "Intégration sur réseau structuré avec alimentation centralisée."),
                    ("Systèmes DVR / NVR et postes de contrôle", "Enregistrement continu, sur détection de mouvement ou par plages horaires."),
                    ("Accès distant sécurisé sur smartphone", "Paramétrage des applications mobiles et droits utilisateurs."),
                ],
            },
            {
                "name": "Contrôle d'accès",
                "slug": "controle-dacces",
                "icon": "key-round",
                "short": "Biométrie, lecteurs de badges RFID, digicodes, serrures électroniques et portiques de gestion des entrées.",
                "detail": (
                    "Maîtrisez précisément qui accède à vos locaux, à quelles zones et sur quelles plages horaires.\n\n"
                    "Nos solutions de contrôle d'accès s'intègrent sur portes existantes, portails, sas sécurisés et zones sensibles."
                ),
                "featured": True,
                "benefits": [
                    ("Traçabilité des entrées et sorties", "Historique horodaté et gestion instantanée des badges perdus ou révoqués."),
                    ("Niveaux de droits personnalisés", "Restriction par service, par horaire ou par niveau de sensibilité."),
                ],
                "offerings": [
                    ("Terminaux biométriques & lecteurs de badges", "Identification rapide par empreinte, badge crypté ou code."),
                    ("Ventouses, gâches et serrures électroniques", "Verrouillage fiable avec déverrouillage d'urgence conforme."),
                    ("Portiques, tourniquets et gestion multi-portes", "Contrôle des flux pour entreprises, écoles et administrations."),
                ],
            },
            {
                "name": "Sécurité incendie",
                "slug": "securite-incendie",
                "icon": "flame",
                "short": "Détecteurs de fumée et de chaleur, centrales d'alarme incendie, signalisation, extincteurs et prévention.",
                "detail": (
                    "La détection précoce et l'alerte immédiate sont déterminantes pour protéger les vies humaines et limiter les dégâts matériels.\n\n"
                    "JUST SECUR assure l'installation, la mise en conformité et la vérification de vos dispositifs de sécurité incendie."
                ),
                "featured": True,
                "benefits": [
                    ("Détection rapide et fiable", "Capteurs optiques de fumée, détecteurs thermovélocimétriques et déclencheurs manuels."),
                    ("Alerte claire et évacuation guidée", "Sirènes, diffuseurs lumineux et plans de prévention adaptés au bâtiment."),
                ],
                "offerings": [
                    ("Centrales SSI et détection incendie", "Systèmes conventionnels ou adressables selon la taille du site."),
                    ("Extincteurs et moyens de première intervention", "Fourniture, implantation stratégique et suivi périodique."),
                    ("Éclairage de sécurité et signalétique", "Blocs autonomes d'éclairage de sécurité (BAES) et repérage des issues."),
                ],
            },
            {
                "name": "Installations électriques",
                "slug": "installations-electriques",
                "icon": "zap",
                "short": "Réseaux électriques, câblage, tableaux divisionnaires, éclairage intérieur/extérieur, maintenance et mise en conformité.",
                "detail": (
                    "Une infrastructure électrique saine est la base de toute installation fiable et sécurisée.\n\n"
                    "Nos techniciens réalisent vos réseaux courant fort, tableaux de protection, éclairages techniques et remises aux normes."
                ),
                "featured": True,
                "benefits": [
                    ("Sécurité des personnes et des équipements", "Protections différentielles, disjoncteurs calibrés et mise à la terre soignée."),
                    ("Évolutivité et lisibilité", "Tableaux repérés, schémas clairs et circuits dédiés pour les équipements critiques."),
                ],
                "offerings": [
                    ("Conception et pose de tableaux électriques", "Coffrets résidentiels et armoires tertiaires ou industrielles."),
                    ("Câblage général et circuits spécialisés", "Alimentation dédiée pour serveurs, sécurité et climatisation."),
                    ("Éclairage professionnel et mise en conformité", "Solutions LED haute efficacité et diagnostic de vétusté."),
                ],
            },
            {
                "name": "Réseaux informatiques et télécommunications",
                "slug": "reseaux-informatiques-et-telecommunications",
                "icon": "network",
                "short": "Câblage structuré, baies de brassage, réseaux LAN, Wi-Fi professionnel haute densité et liaisons fibre optique.",
                "detail": (
                    "Vos outils métiers, caméras IP et téléphonies dépendent d'un réseau stable, rapide et bien organisé.\n\n"
                    "JUST SECUR conçoit et déploie des réseaux câblés, baies informatiques et couvertures Wi-Fi professionnelles sans zones blanches."
                ),
                "featured": True,
                "benefits": [
                    ("Débit stable et latence maîtrisée", "Câblage certifié Cat.6 / Cat.6A et liaisons fibre optique inter-bâtiments."),
                    ("Baies brassées et maintenables", "Organisation rigoureuse des panneaux de brassage, switches et routeurs."),
                ],
                "offerings": [
                    ("Installation et brassage de baies informatiques", "Intégration propre, repérage des ports et gestion thermique."),
                    ("Réseaux LAN & fibre optique", "Desserte des postes de travail et interconnexion longue distance."),
                    ("Wi-Fi professionnel managé", "Bornes haute densité avec séparation réseau invités et réseau interne."),
                ],
            },
            {
                "name": "Alarmes et anti-intrusion",
                "slug": "alarmes-et-anti-intrusion",
                "icon": "bell-ring",
                "short": "Détecteurs de mouvement, contacts d'ouverture, alarmes connectées, sirènes intérieures/extérieures et alertes mobiles.",
                "detail": (
                    "Dissuadez les tentatives d'effraction avant l'intrusion grâce à une détection périmétrique et volumétrique précise.\n\n"
                    "Nos centrales d'alarme filaires ou radio sécurisées notifient instantanément les personnes habilitées en cas d'anomalie."
                ),
                "featured": True,
                "benefits": [
                    ("Dissuasion immédiate", "Sirènes puissantes, flashs visibles et levée de doute associée à la vidéo."),
                    ("Pilotage simple au quotidien", "Armement par zones (jour/nuit/périphérie) par badge, clavier ou mobile."),
                ],
                "offerings": [
                    ("Détecteurs volumétriques et périmétriques", "Protection des ouvertures, couloirs, vitrines et abords."),
                    ("Centrales anti-intrusion connectées", "Transmission multi-canaux et alimentation secourue sur batterie."),
                    ("Sirènes et dispositifs d'alerte", "Avertisseurs intérieurs et extérieurs auto-protégés contre l'arrachement."),
                ],
            },
            {
                "name": "Automatisation et domotique",
                "slug": "automatisation-et-domotique",
                "icon": "cpu",
                "short": "Motorisation de portails et accès, interphones vidéo, visiophones IP, pilotage d'éclairage et bâtiments intelligents.",
                "detail": (
                    "Alliez confort d'utilisation, contrôle des entrées et maîtrise énergétique grâce à nos solutions d'automatisation.\n\n"
                    "Nous équipons résidences, immeubles et locaux professionnels en motorisations fiables et interphonie vidéo connectée."
                ),
                "featured": True,
                "benefits": [
                    ("Accueil sécurisé des visiteurs", "Identification audio et vidéo avant ouverture, même à distance."),
                    ("Automatisation fiable des accès", "Portails coulissants ou battants avec cellules de sécurité et débrayage manuel."),
                ],
                "offerings": [
                    ("Motorisation de portails et barrières", "Dimensionnement adapté au poids, à la fréquence d'ouverture et au vent."),
                    ("Visiophones et interphones IP", "Renvoi d'appel sur moniteur intérieur et application mobile."),
                    ("Scénarios domotiques et gestion technique", "Automatisation d'éclairage, volets, ouvrants et alertes techniques."),
                ],
            },
            {
                "name": "Maintenance et assistance technique",
                "slug": "maintenance-et-assistance-technique",
                "icon": "wrench",
                "short": "Entretien préventif, dépannage rapide, diagnostic multi-systèmes, réparation et contrats de suivi annuel.",
                "detail": (
                    "Un système de sécurité ou une installation électrique n'est fiable que s'il est régulièrement vérifié.\n\n"
                    "JUST SECUR assure la maintenance préventive et corrective de vos équipements, même sur des parcs déjà installés."
                ),
                "featured": True,
                "benefits": [
                    ("Continuité de protection assurée", "Détection proactive des batteries vieillissantes, disques saturés ou capteurs encrassés."),
                    ("Intervention rapide sur panne", "Diagnostic structuré, remplacement de composants et remise en service."),
                ],
                "offerings": [
                    ("Contrats de maintenance préventive", "Visites périodiques planifiées avec rapport d'état complet."),
                    ("Dépannage et audit d'installations existantes", "Reprise, remise en état et optimisation de systèmes hétérogènes."),
                    ("Assistance et accompagnement technique", "Support aux utilisateurs et mise à jour des configurations."),
                ],
            },
            {
                "name": "Énergie et alimentation de secours",
                "slug": "energie-et-alimentation-de-secours",
                "icon": "battery-charging",
                "short": "Onduleurs (UPS), solutions solaires hybrides, parcs batteries, protection contre les surtensions et continuité électrique.",
                "detail": (
                    "Les coupures de courant et variations de tension fragilisent les caméras, serveurs, contrôleurs d'accès et équipements sensibles.\n\n"
                    "Nous dimensionnons des solutions d'autonomie électrique et de protection adaptées à vos équipements critiques."
                ),
                "featured": True,
                "benefits": [
                    ("Zéro interruption des systèmes critiques", "Maintien en fonctionnement de la vidéosurveillance, des alarmes et du réseau."),
                    ("Protection contre les surtensions", "Parafoudres, régulation et filtrage adaptés aux équipements électroniques."),
                ],
                "offerings": [
                    ("Onduleurs (UPS) pour baies et sécurité", "Calcul d'autonomie sur mesure selon la charge réelle."),
                    ("Systèmes solaires et parcs batteries", "Backup hybride propre et silencieux pour sites résidentiels ou isolés."),
                    ("Protection électrique et parafoudres", "Sécurisation des lignes d'alimentation et de communication."),
                ],
            },
            {
                "name": "Audit, étude de sécurité et conseil",
                "slug": "audit-etude-de-securite-et-conseil",
                "icon": "clipboard-list",
                "short": "Diagnostic complet des vulnérabilités, schéma directeur de sûreté et cahier des charges technique avant travaux.",
                "detail": (
                    "Avant d'investir dans des équipements, disposez d'une vision objective et structurée des risques de votre site.\n\n"
                    "JUST SECUR réalise des audits techniques complets et vous accompagne dans la planification par phases de vos installations."
                ),
                "featured": False,
                "benefits": [
                    ("Investissement maîtrisé", "Priorisation des points critiques sans suréquipement inutile."),
                    ("Cohérence globale des systèmes", "Architecture pensée pour faire dialoguer vidéo, accès, alarme et réseau."),
                ],
                "offerings": [
                    ("Audit de sûreté physique et électronique", "Relevé des zones d'ombre, points d'accès et risques électriques."),
                    ("Rédaction d'architecture technique", "Plans d'implantation et spécifications matérielles détaillées."),
                ],
            },
        ]

        service_image_map = {
            "videosurveillance-et-videoprotection": "cctv",
            "controle-dacces": "access_control",
            "securite-incendie": "fire_safety",
            "installations-electriques": "electrical",
            "reseaux-informatiques-et-telecommunications": "network",
            "alarmes-et-anti-intrusion": "alarm",
            "automatisation-et-domotique": "domotics",
            "maintenance-et-assistance-technique": "maintenance",
            "energie-et-alimentation-de-secours": "solar_ups",
            "audit-etude-de-securite-et-conseil": "audit",
        }
        service_objs = {}
        for idx, sdata in enumerate(services_seed, start=1):
            svc, created = Service.objects.get_or_create(
                slug=sdata["slug"],
                defaults={
                    "name": sdata["name"],
                    "icon_name": sdata["icon"],
                    "short_description": sdata["short"],
                    "detailed_description": sdata["detail"],
                    "is_featured": sdata["featured"],
                    "display_order": idx,
                    "is_published": True,
                    "is_demo": False,
                    "meta_title": f"{sdata['name']} | JUST SECUR",
                    "meta_description": sdata["short"][:155],
                },
            )
            stock_key = service_image_map.get(sdata["slug"])
            if stock_key and not svc.image:
                attach_stock_image(svc, "image", stock_key)
                svc.image_alt = sdata["name"]
                svc.save()
            if created:
                for b_idx, (bt, bd) in enumerate(sdata["benefits"], start=1):
                    ServiceBenefit.objects.create(service=svc, title=bt, description=bd, display_order=b_idx)
                for o_idx, (ot, od) in enumerate(sdata["offerings"], start=1):
                    ServiceOffering.objects.create(service=svc, title=ot, description=od, display_order=o_idx)
            service_objs[sdata["slug"]] = svc

        # 7. Secteurs d'intervention
        sectors_seed = [
            (
                "Particuliers et résidences",
                "particuliers-et-residences",
                "home",
                "Protection discrète et efficace pour villas, appartements et résidences principales ou secondaires.",
                "Sécurisez votre foyer avec des systèmes simples à piloter : alarmes connectées, caméras discrètes, visiophones, motorisation de portail et sécurisation électrique.",
                ["alarmes-et-anti-intrusion", "videosurveillance-et-videoprotection", "automatisation-et-domotique", "installations-electriques"],
            ),
            (
                "Entreprises et bureaux",
                "entreprises-et-bureaux",
                "building-2",
                "Continuité d'activité, contrôle des accès collaborateurs et infrastructure réseau structurée.",
                "De l'accueil des visiteurs aux salles serveurs, nous déployons des solutions intégrées alliant badges d'accès, baies informatiques, Wi-Fi professionnel et onduleurs.",
                ["controle-dacces", "reseaux-informatiques-et-telecommunications", "videosurveillance-et-videoprotection", "energie-et-alimentation-de-secours"],
            ),
            (
                "Commerces et magasins",
                "commerces-et-magasins",
                "store",
                "Prévention de la démarque, protection des espaces de vente, caisses et réserves.",
                "Caméras haute définition sur les zones sensibles, alarmes anti-intrusion, sécurité incendie et éclairage adapté pour protéger votre activité au quotidien.",
                ["videosurveillance-et-videoprotection", "alarmes-et-anti-intrusion", "securite-incendie", "installations-electriques"],
            ),
            (
                "Établissements scolaires et universitaires",
                "etablissements-scolaires-et-universitaires",
                "graduation-cap",
                "Contrôle des entrées, sécurisation des campus et alerte incendie conforme.",
                "Gestion maîtrisée des flux d'élèves et visiteurs par portiques ou visiophonie, couverture réseau étendue et dispositifs de prévention incendie.",
                ["controle-dacces", "securite-incendie", "videosurveillance-et-videoprotection", "reseaux-informatiques-et-telecommunications"],
            ),
            (
                "Hôtels et restaurants",
                "hotels-et-restaurants",
                "utensils",
                "Accueil serein des clients, Wi-Fi haute disponibilité et conformité sécurité des établissements recevant du public.",
                "Combinez contrôle d'accès par badge ou serrure électronique, vidéosurveillance des zones techniques, détection incendie et réseaux Wi-Fi fiables.",
                ["controle-dacces", "reseaux-informatiques-et-telecommunications", "securite-incendie", "videosurveillance-et-videoprotection"],
            ),
            (
                "Administrations et institutions",
                "administrations-et-institutions",
                "landmark",
                "Sûreté des bâtiments publics, gestion multi-niveaux des accès et fiabilité des infrastructures.",
                "Déploiement d'architectures rigoureuses pour sites administratifs : contrôle d'accès hiérarchisé, vidéosurveillance, câblage fibre et maintenance contractuelle.",
                ["controle-dacces", "videosurveillance-et-videoprotection", "securite-incendie", "maintenance-et-assistance-technique"],
            ),
            (
                "Industries et entrepôts",
                "industries-et-entrepots",
                "factory",
                "Protection périmétrique de grandes surfaces, sécurité incendie et alimentation secourue.",
                "Surveillance longue portée des quais et zones de stockage, contrôle d'accès poids lourds, armoires électriques et prévention incendie adaptée aux sites étendus.",
                ["videosurveillance-et-videoprotection", "securite-incendie", "installations-electriques", "energie-et-alimentation-de-secours"],
            ),
            (
                "Chantiers et sites professionnels",
                "chantiers-et-sites-professionnels",
                "hard-hat",
                "Sécurisation temporaire ou pérenne des périmètres, bases vie et équipements de chantier.",
                "Systèmes autonomes, détection périmétrique, éclairage technique et alimentation de secours pour prévenir vols et dégradations sur site.",
                ["videosurveillance-et-videoprotection", "alarmes-et-anti-intrusion", "energie-et-alimentation-de-secours", "installations-electriques"],
            ),
        ]
        for idx, (name, slug, icon, short, desc, rec_slugs) in enumerate(sectors_seed, start=1):
            sector, created = Sector.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "icon_name": icon,
                    "short_description": short,
                    "description": desc,
                    "display_order": idx,
                    "is_published": True,
                    "is_demo": False,
                    "meta_title": f"{name} | Secteurs JUST SECUR",
                    "meta_description": short[:155],
                },
            )
            if created:
                sector.recommended_services.set([service_objs[s] for s in rec_slugs if s in service_objs])

        # 8. Catégories & réalisations de démonstration (is_demo=True)
        categories_seed = [
            ("Vidéosurveillance & Contrôle d'accès", "videosurveillance-controle-acces"),
            ("Sécurité incendie & Alarmes", "securite-incendie-alarmes"),
            ("Électricité & Énergie de secours", "electricite-energie-secours"),
            ("Réseaux & Domotique", "reseaux-domotique"),
        ]
        cat_objs = {}
        for idx, (cname, cslug) in enumerate(categories_seed, start=1):
            cat, _ = ProjectCategory.objects.get_or_create(
                slug=cslug,
                defaults={"name": cname, "display_order": idx, "is_published": True},
            )
            cat_objs[cslug] = cat

        projects_seed = [
            (
                "Déploiement vidéosurveillance IP et contrôle d'accès pour immeuble de bureaux",
                "deploiement-videosurveillance-ip-bureaux-demo",
                "videosurveillance-controle-acces",
                "videosurveillance-et-videoprotection",
                "Vidéosurveillance IP PoE & lecteurs de badges RFID",
                "Site tertiaire (Exemple de démonstration)",
                "Installation de caméras dômes et tubes haute définition reliées à un NVR centralisé, associée à un contrôle d'accès par badge sur les entrées principales et zones sensibles.",
                True,
            ),
            (
                "Sécurisation incendie et alarme anti-intrusion d'un espace commercial",
                "securisation-incendie-espace-commercial-demo",
                "securite-incendie-alarmes",
                "securite-incendie",
                "Détection incendie, extincteurs & alarme connectée",
                "Zone commerciale (Exemple de démonstration)",
                "Mise en place d'une centrale de détection incendie, implantation d'extincteurs réglementaires, éclairage de sécurité et alarme intrusion multi-zones.",
                True,
            ),
            (
                "Refonte de tableau électrique et onduleurs de secours pour centre technique",
                "refonte-tableau-electrique-onduleurs-demo",
                "electricite-energie-secours",
                "installations-electriques",
                "Tableau divisionnaire, parafoudre & alimentation secourue UPS",
                "Bâtiment professionnel (Exemple de démonstration)",
                "Réorganisation complète de la distribution électrique, séparation des circuits informatiques critiques et intégration d'onduleurs pour garantir la continuité de service.",
                True,
            ),
            (
                "Câblage structuré, baie de brassage et Wi-Fi professionnel multi-étages",
                "cablage-baie-brassage-wifi-pro-demo",
                "reseaux-domotique",
                "reseaux-informatiques-et-telecommunications",
                "Baie 42U, câblage Cat.6A, fibre optique & bornes Wi-Fi",
                "Immeuble d'entreprise (Exemple de démonstration)",
                "Déploiement complet de la baie informatique principale, brassage certifié des postes de travail et couverture Wi-Fi managée haute densité.",
                True,
            ),
            (
                "Motorisation de portail, visiophonie IP et alarme résidentielle",
                "motorisation-portail-visiophonie-demo",
                "reseaux-domotique",
                "automatisation-et-domotique",
                "Portail automatisé, interphone vidéo & détection périmétrique",
                "Résidence privée (Exemple de démonstration)",
                "Intégration d'une motorisation silencieuse avec cellules photoélectriques, couplée à un visiophone connecté et une alarme périphérique.",
                False,
            ),
            (
                "Système hybride solaire et autonomie de vidéosurveillance pour entrepôt",
                "autonomie-solaire-videosurveillance-entrepot-demo",
                "electricite-energie-secours",
                "energie-et-alimentation-de-secours",
                "Backup solaire, batteries & caméras longue portée",
                "Site logistique (Exemple de démonstration)",
                "Alimentation secourue dédiée aux équipements de sécurité et éclairage extérieur afin de maintenir une surveillance continue même en cas de coupure réseau.",
                False,
            ),
        ]
        project_image_map = {
            "deploiement-videosurveillance-ip-bureaux-demo": ("cctv", ["access_control", "hero_security"]),
            "securisation-incendie-espace-commercial-demo": ("fire_safety", ["alarm"]),
            "refonte-tableau-electrique-onduleurs-demo": ("electrical", ["solar_ups"]),
            "cablage-baie-brassage-wifi-pro-demo": ("network", ["audit"]),
            "motorisation-portail-visiophonie-demo": ("domotics", ["alarm"]),
            "autonomie-solaire-videosurveillance-entrepot-demo": ("solar_ups", ["cctv"]),
        }
        for idx, (title, slug, cat_slug, svc_slug, ptype, loc, desc, feat) in enumerate(projects_seed, start=1):
            proj, _ = Project.objects.get_or_create(
                slug=slug,
                defaults={
                    "title": title,
                    "category": cat_objs[cat_slug],
                    "service": service_objs.get(svc_slug),
                    "prestation_type": ptype,
                    "location": loc,
                    "completion_date": timezone.now().date(),
                    "short_summary": desc[:180],
                    "description": desc,
                    "is_featured": feat,
                    "display_order": idx,
                    "is_published": True,
                    "is_demo": True,
                },
            )
            main_key, gal_keys = project_image_map.get(slug, (None, []))
            if main_key and not proj.main_image:
                attach_stock_image(proj, "main_image", main_key)
                proj.main_image_alt = title
                proj.save()
            if not proj.gallery_images.exists():
                for g_idx, g_key in enumerate(gal_keys, start=1):
                    pimg = ProjectImage(project=proj, caption=f"{title} — vue complémentaire {g_idx}", display_order=g_idx)
                    attach_stock_image(pimg, "image", g_key)
                    if pimg.image:
                        pimg.save()

        # 9. Témoignages d'exemple (masqués par défaut tant que demo_mode=False)
        if not Testimonial.objects.exists():
            demo_testimonials = [
                ("Exemple — Responsable exploitation (Démonstration)", "Entreprise tertiaire", "Emplacement de démonstration : remplacez ce texte par un véritable retour client depuis l'administration ou désactivez le mode démonstration."),
                ("Exemple — Gérant de commerce (Démonstration)", "Commerce de proximité", "Emplacement de démonstration : destiné uniquement à visualiser la mise en page des avis clients avant la mise en ligne."),
            ]
            for idx, (name, role, text) in enumerate(demo_testimonials, start=1):
                Testimonial.objects.create(
                    client_name=name,
                    role_or_company=role,
                    content=text,
                    rating=5,
                    display_order=idx,
                    is_published=True,
                    is_demo=True,
                )

        # 10. FAQ initiale
        faq_cats = [
            ("Études & Devis", "etudes-et-devis"),
            ("Vidéosurveillance & Alarmes", "videosurveillance-et-alarmes"),
            ("Électricité, Réseaux & Maintenance", "electricite-reseaux-maintenance"),
        ]
        faq_cat_objs = {}
        for idx, (fname, fslug) in enumerate(faq_cats, start=1):
            fc, _ = FAQCategory.objects.get_or_create(slug=fslug, defaults={"name": fname, "display_order": idx, "is_published": True})
            faq_cat_objs[fslug] = fc

        if not FAQItem.objects.exists():
            faqs = [
                ("etudes-et-devis", None, "Comment obtenir un devis adapté à mon bâtiment ?", "Vous pouvez remplir notre formulaire de demande de devis en ligne en précisant le type de site et le service souhaité. Un technicien analyse votre demande et propose si nécessaire une visite technique avant chiffrage définitif."),
                ("etudes-et-devis", None, "Intervenez-vous aussi bien chez les particuliers que pour les professionnels ?", "Oui. JUST SECUR équipe les résidences individuelles comme les bureaux, commerces, entrepôts, établissements scolaires, hôtels et institutions publiques."),
                ("videosurveillance-et-alarmes", "videosurveillance-et-videoprotection", "Puis-je consulter mes caméras à distance depuis mon téléphone ?", "Oui, nos systèmes NVR et caméras IP permettent une consultation sécurisée en temps réel et en relecture depuis smartphone ou ordinateur, sous réserve d'une connexion internet sur le site."),
                ("videosurveillance-et-alarmes", "alarmes-et-anti-intrusion", "Que se passe-t-il en cas de coupure de courant sur mon alarme ou mes caméras ?", "Nos centrales d'alarme disposent d'une batterie de secours intégrée, et nous pouvons coupler votre vidéosurveillance et votre réseau à un onduleur ou système de secours électrique."),
                ("electricite-reseaux-maintenance", "maintenance-et-assistance-technique", "Proposez-vous des contrats de maintenance sur des installations déjà existantes ?", "Oui, après un audit de reprise pour vérifier l'état du matériel et du câblage, nous pouvons assurer la maintenance préventive et le dépannage de vos systèmes existants."),
                ("electricite-reseaux-maintenance", "installations-electriques", "Réalisez-vous la mise en conformité de tableaux électriques anciens ?", "Oui, nous diagnostiquons les installations existantes et assurons le remplacement des tableaux vétustes, l'ajout de protections différentielles et la mise aux normes des circuits."),
            ]
            for idx, (cslug, svc_slug, q, a) in enumerate(faqs, start=1):
                FAQItem.objects.create(
                    category=faq_cat_objs[cslug],
                    related_service=service_objs.get(svc_slug) if svc_slug else None,
                    question=q,
                    answer=a,
                    display_order=idx,
                    is_published=True,
                    is_demo=True,
                )

        self.stdout.write(self.style.SUCCESS("Initialisation JUST SECUR terminée avec succès."))
