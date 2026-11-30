# Architecture & Charte Graphique — JUST SECUR

## 1. Analyse du logo officiel & Charte graphique

### Analyse du logo (`media_1795995370533_78dd6926.jpg`, 229 × 185 px)
- **Symbole** : Un anneau orbital dynamique bleu profond entourant un noyau central sphérique bleu, surmonté d'une flamme stylisée ambre doré, posé sur une ombre horizontale discrète.
- **Logotype** : `JUST SECUR` en capitales serif institutionnelles, bleu profond sur fond clair (`#F8F8F8`).
- **Valeurs visuelles portées** :
  - **Protection 360° & Maîtrise technologique** (anneau orbital bleu `#096199`)
  - **Vigilance, Sécurité incendie & Énergie** (flamme ambre `#F9A91D`)
  - **Sérieux, Pérennité & Confiance** (typographie structurée et contrastes nets)

### Variables CSS globales (`static/css/tokens.css`)
| Rôle | Token CSS | Valeur | Usage |
|---|---|---|---|
| Primaire | `--color-primary` | `#096199` | Liens, titres d'accent, icônes clés, bordures actives |
| Primaire foncé | `--color-primary-dark` | `#063F66` | Survol boutons bleus, dégradés sobres, badges |
| Marine profond | `--color-navy` | `#0A192F` | Sections sombres, pied de page, contrastes forts |
| Accent | `--color-accent` | `#F9A91D` | Bouton principal "Demander un devis", indicateurs clés |
| Accent foncé | `--color-accent-dark` | `#D98A08` | Survol des boutons ambre |
| Accent doux | `--color-accent-soft` | `#FEF6E6` | Fond de badges ou alertes de mise en valeur |
| Fond page | `--color-bg` | `#F8FAFC` | Fond général (harmonisé au fond du logo) |
| Surface carte | `--color-surface` | `#FFFFFF` | Cartes, formulaires, modales |
| Texte principal | `--color-text` | `#0F172A` | Titres, texte fort |
| Texte courant | `--color-text-muted` | `#334155` | Paragraphes |
| Texte secondaire | `--color-text-light` | `#64748B` | Légendes, métadonnées |
| Bordure | `--color-border` | `#E2E8F0` | Séparateurs, contours de cartes |
| Succès / Alerte / Erreur / Info | `--color-success / warning / danger / info` | `#15803D / #B45309 / #B91C1C / #0369A1` | Messages et statuts |

### Typographie & Icônes
- **Titres** : `'Plus Jakarta Sans', system-ui, -apple-system, sans-serif` (600/700/800)
- **Corps de texte** : `'Inter', system-ui, -apple-system, sans-serif` (400/500/600)
- **Bibliothèque d'icônes unique** : **Lucide Icons** (embarquée localement, sans aucun emoji).
- **Système CSS** : CSS3 modulaire pur (Grid / Flexbox, Mobile-First, `prefers-reduced-motion`).

---

## 2. Arborescence du site (compatible `i18n_patterns`)

- `/` — Accueil (Hero, aperçu services, pourquoi nous choisir, réalisations vedettes, secteurs, témoignages conditionnels, chiffres clés conditionnels, CTA final)
- `/a-propos/` — À propos (présentation, histoire, mission, vision, valeurs, engagements, méthode de travail en 6 étapes, équipe conditionnelle)
- `/services/` — Catalogue complet des services
- `/services/<slug>/` — Fiche détaillée d'un service (avantages, prestations, FAQ liée, bouton devis pré-rempli)
- `/realisations/` — Portfolio filtrable par catégorie
- `/realisations/<slug>/` — Fiche réalisation avec galerie photo Lightbox
- `/secteurs/` — Secteurs d'intervention
- `/secteurs/<slug>/` — Détail secteur et services recommandés
- `/contact/` — Coordonnées, horaires, carte (Google Maps / OpenStreetMap si renseignée), responsables, formulaire de contact anti-spam
- `/devis/` — Demande de devis multi-étapes avec pièces jointes
- `/devis/confirmation/<reference>/` — Confirmation avec numéro de référence unique
- `/faq/` — Questions fréquentes filtrables par catégorie
- `/mentions-legales/` — Mentions légales administrables
- `/politique-de-confidentialite/` — Politique de confidentialité administrable
- `/sitemap.xml` & `/robots.txt` — SEO technique
- `/<ADMIN_URL>/` — Portail d'administration personnalisé et sécurisé (URL non standard configurable)

---

## 3. Architecture Django & Schéma de Base de Données

### Applications
1. **`core`** : Modèles abstraits (`TimeStampedModel`, `PublishableModel`, `OrderedModel`, `SEOModel`, `DemoContentModel`), `SiteSettings` (singleton), `PageContent` (textes et SEO par page), `HeroSection` / `HeroSlide`, `WhyChooseUsItem`, `KeyFigure` (masqué si vide), `LegalDocument`.
2. **`about`** : `AboutPage` (singleton), `WorkStep`, `TeamMember`.
3. **`services`** : `Service`, `ServiceBenefit`, `ServiceOffering`.
4. **`sectors`** : `Sector` (M2M `recommended_services` -> `services.Service`).
5. **`projects`** : `ProjectCategory`, `Project` (FK `category`, `is_demo`), `ProjectImage` (FK `project`, ordre drag-and-drop).
6. **`contacts`** : `CompanyContactPerson`, `ContactMessage` (FK `service`, FK `assigned_to`), `QuoteRequest` (référence unique, FK `service`, `attachment`, FK `assigned_to`), `RequestActivityLog` (historique de suivi).
7. **`testimonials`** : `Testimonial` (`is_demo`, `rating`, `is_published`).
8. **`faq`** : `FAQCategory`, `FAQItem` (FK `category`, FK optionnelle `related_service`).

### Relations clés
- `Service` 1──N `ServiceBenefit`, 1──N `ServiceOffering`, 1──N `FAQItem`, N──M `Sector`
- `ProjectCategory` 1──N `Project` 1──N `ProjectImage`
- `Service` 1──N `ContactMessage`, 1──N `QuoteRequest`
- `User` (staff) 1──N `ContactMessage` / `QuoteRequest` (responsable assigné)
- `ContactMessage` / `QuoteRequest` 1──N `RequestActivityLog`
