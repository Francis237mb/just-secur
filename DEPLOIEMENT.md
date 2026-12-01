ddddd# Guide de déploiement Vercel, PostgreSQL & Cloudinary — JUST SECUR

> **Rappel important concernant l'hébergement Vercel :** L'offre gratuite **Hobby** de Vercel est réservée à un usage personnel et non commercial. Avant de publier officiellement le site d'une entreprise comme **JUST SECUR**, vérifiez les conditions d'utilisation actuelles de Vercel et passez sur une offre **Pro** si votre usage l'exige.

---

## Partie 1 : Ce qui a été préparé dans le projet

| Fichier | Modification / Ajout | Rôle |
|---|---|---|
| [config/settings/base.py](config/settings/base.py) | Lecture de `DATABASE_URL`, `CLOUDINARY_URL`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `CUSTOM_DOMAIN`, `EMAIL_HOST`, `IS_VERCEL` | Bascule automatiquement vers PostgreSQL et Cloudinary quand les variables sont présentes, tout en conservant le fonctionnement local (SQLite/MySQL + médias locaux) lorsqu'elles sont absentes. Désactive l'écriture de fichiers de logs sur disque en environnement Vercel (`console` uniquement). |
| [config/settings/prod.py](config/settings/prod.py) | `CompressedStaticFilesStorage` (WhiteNoise), `SECURE_PROXY_SSL_HEADER`, HSTS, cookies sécurisés | Sécurise la production derrière le proxy HTTPS de Vercel et sert les fichiers statiques compressés sans erreur de manifeste. |
| [core/utils/images.py](core/utils/images.py) | Vérification `getattr(field_file, "_committed", True)` | Évite de retélécharger ou ré-optimiser des images déjà stockées sur Cloudinary lors d'une modification de texte. |
| [core/management/commands/upload_media_to_cloudinary.py](core/management/commands/upload_media_to_cloudinary.py) | Nouvelle commande Django | Transfère vers Cloudinary les images locales référencées en base en conservant exactement les mêmes chemins relatifs (idempotente, options `--dry-run`, `--overwrite`, `--all-uploads`). |
| [requirements.txt](requirements.txt) | Ajout de `dj-database-url`, `psycopg2-binary`, `cloudinary`, `django-cloudinary-storage` | Dépendances de production compatibles avec le build Linux de Vercel (sans `mysqlclient`). |
| [requirements-dev.txt](requirements-dev.txt) | Nouveau fichier incluant `-r requirements.txt` + `mysqlclient`, `PyMySQL` | Conserve la compatibilité MySQL pour le développement local. |
| [.python-version](.python-version) | Contient `3.12` | Fixe la version de Python utilisée par Vercel lors du build. |
| [.gitignore](.gitignore) | Ajout de `backup_*.json`, `datadump*.json`, `dump.json`, `.vercel/` | Empêche d'envoyer des sauvegardes de base de données ou fichiers locaux sensibles sur GitHub. |
| [.env.example](.env.example) | Documentation complète de toutes les variables | Modèle à copier vers `.env` en local ou à saisir dans le tableau de bord Vercel. |

### Limitations spécifiques à Vercel (Serverless) à connaître
- **Disque non persistant :** seul `/tmp` est accessible en écriture temporaire. Les médias sont donc obligatoirement stockés sur **Cloudinary** et les journaux sont envoyés sur la sortie standard (visibles dans *Vercel > Logs*).
- **Taille des pièces jointes de devis :** les fonctions serverless Vercel limitent la taille du corps d'une requête HTTP à environ **4,5 Mo**. Les pièces jointes de devis restent donc sûres jusqu'à ~4 Mo.
- **Limitation de débit (rate-limiting) :** `LocMemCache` est propre à chaque instance serverless. En cas de trafic élevé nécessitant un rate-limiting partagé, un cache Redis externe (ex. Upstash) pourra être branché ultérieurement.
- **Tâches de fond / WebSockets :** non supportés nativement sur Vercel Functions (non utilisés par ce site vitrine).

---

## Partie 2 : Ce que vous devez faire vous-même (dans l'ordre)

### Étape 1 — Mettre à jour votre dépôt GitHub
Dans PowerShell, depuis le dossier du projet, vérifiez les fichiers modifiés puis créez un commit et poussez sur votre dépôt GitHub :
```powershell
git status
git add .
git commit -m "chore: preparation deploiement Vercel PostgreSQL et Cloudinary"
git push origin main
```

### Étape 2 — Créer la base de données PostgreSQL en ligne (Neon ou Supabase)
1. Créez un compte sur **Neon** (`neon.tech`) ou **Supabase** (`supabase.com`).
2. Créez un nouveau projet (choisissez une région proche de vos visiteurs, ex. Europe).
3. Copiez l'**URL de connexion PostgreSQL** (`Connection string` / `URI`) :
   - Sur **Neon** : *Dashboard > Connection Details* (assurez-vous qu'elle se termine par `?sslmode=require`).
   - Sur **Supabase** : *Project Settings > Database > Connection string > URI* (utilisez le mode *Transaction pooler* ou *Session pooler* si vous êtes en serverless).
4. Gardez cette URL pour les étapes 5 et 6 (ne la publiez jamais).

### Étape 3 — Créer le compte Cloudinary
1. Créez un compte gratuit sur **Cloudinary** (`cloudinary.com`).
2. Dans le **Dashboard** (*Programmable Media > Dashboard*), repérez la section **API Environment variable**.
3. Copiez la valeur complète de `CLOUDINARY_URL` au format :
   `cloudinary://<API_KEY>:<API_SECRET>@<CLOUD_NAME>`

### Étape 4 — Importer le projet dans Vercel
1. Connectez-vous sur **Vercel** (`vercel.com`) avec votre compte GitHub.
2. Cliquez sur **Add New... > Project** et sélectionnez votre dépôt `just-secur`.
3. Dans **Build and Development Settings** :
   - **Framework Preset** : laissez *Other* (ou détection automatique Django via `manage.py`).
   - **Build Command** : saisissez `python manage.py collectstatic --noinput`
   - **Install Command** : `pip install -r requirements.txt` (par défaut).
4. Avant ou juste après le premier déploiement, configurez les variables d'environnement à l'étape suivante.

### Étape 5 — Saisir les variables d'environnement dans Vercel
Allez dans **Project Settings > Environment Variables** et ajoutez les variables suivantes (cochez *Production*) :

| Nom de la variable | Rôle | Où trouver la valeur | Exemple factice |
|---|---|---|---|
| `DJANGO_SETTINGS_MODULE` | Active les réglages de production | Fixe | `config.settings.prod` |
| `SECRET_KEY` | Clé de signature cryptographique Django | Générer en PowerShell (voir ci-dessous) | `9xK#mP2...50caracteres...` |
| `DEBUG` | Désactive le mode debug en ligne | Fixe | `False` |
| `ALLOWED_HOSTS` | Domaines autorisés par Django | Fixe + votre futur domaine | `.vercel.app` |
| `CSRF_TRUSTED_ORIGINS` | Origines HTTPS autorisées pour les formulaires | URL Vercel + futur domaine | `https://*.vercel.app` |
| `ADMIN_URL` | URL secrète de l'administration | Choix libre (sans slash) | `portail-gestion-js` |
| `DATABASE_URL` | Connexion PostgreSQL en ligne | Tableau de bord Neon / Supabase | `postgresql://user:pass@host/db?sslmode=require` |
| `CLOUDINARY_URL` | Stockage externe des images | Tableau de bord Cloudinary | `cloudinary://123456:secret@cloudname` |
| `EMAIL_HOST` | Serveur SMTP pour l'envoi d'e-mails | Votre fournisseur mail (Brevo, Gmail, OVH...) | `smtp.example.com` |
| `EMAIL_PORT` | Port SMTP | Fournisseur mail | `587` |
| `EMAIL_USE_TLS` | Chiffrement TLS SMTP | Fournisseur mail | `True` |
| `EMAIL_HOST_USER` | Identifiant SMTP | Fournisseur mail | `contact@justsecur.example` |
| `EMAIL_HOST_PASSWORD` | Mot de passe / clé SMTP | Fournisseur mail | `mot-de-passe-smtp` |
| `DEFAULT_FROM_EMAIL` | Adresse d'expédition | Votre adresse e-mail | `no-reply@justsecur.example` |
| `CONTACT_NOTIFICATION_EMAIL` | Boîte recevant les alertes devis/contact | Votre adresse e-mail | `devis@justsecur.example` |

Pour générer une `SECRET_KEY` aléatoire localement dans PowerShell :
```powershell
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```
Après avoir enregistré les variables, lancez un **Redeploy** dans Vercel (*Deployments > ... > Redeploy*).

### Étape 6 — Migrer la base de données et envoyer les images depuis PowerShell (Windows)

#### 6.1 Exporter vos données locales (sans changer `.env`)
```powershell
.\.venv\Scripts\python.exe -X utf8 manage.py dumpdata --natural-foreign --natural-primary --exclude contenttypes --exclude auth.permission --exclude admin.logentry --exclude sessions --indent 2 --output backup_local.json
```

#### 6.2 Appliquer les migrations sur PostgreSQL en ligne et importer les données
Dans la **même fenêtre PowerShell**, définissez temporairement `DATABASE_URL` et `CLOUDINARY_URL` en mémoire (sans les enregistrer dans le code) :
```powershell
$env:DATABASE_URL = "COLLEZ_ICI_VOTRE_DATABASE_URL_POSTGRESQL"
$env:CLOUDINARY_URL = "COLLEZ_ICI_VOTRE_CLOUDINARY_URL"

.\.venv\Scripts\python.exe manage.py migrate --noinput
.\.venv\Scripts\python.exe -X utf8 manage.py loaddata backup_local.json
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py upload_media_to_cloudinary
```
> **Astuce :** si vous n'avez pas encore de données locales à conserver, vous pouvez remplacer `dumpdata` / `loaddata` par `.\.venv\Scripts\python.exe manage.py seed_demo` puis `upload_media_to_cloudinary`.  
> Une fois terminé, supprimez le fichier temporaire : `Remove-Item backup_local.json -Force` et fermez la fenêtre PowerShell.

### Étape 7 — Tester le site en ligne (Checklist)
- [ ] Page d'accueil `/` : logo, bannière Hero, services Bento, réalisations, secteurs, bascule mode sombre.
- [ ] Toutes les images s'affichent via des URLs `https://res.cloudinary.com/...`.
- [ ] Les styles CSS et scripts JS se chargent sans erreur dans la console du navigateur.
- [ ] Formulaire de contact `/contact/` : envoi réussi + réception en base (et par e-mail si SMTP configuré).
- [ ] Formulaire de devis `/devis/` : soumission complète avec ou sans pièce jointe (< 4 Mo).
- [ ] Page inexistante `/test-404/` : affiche la page 404 personnalisée.
- [ ] `/sitemap.xml` et `/robots.txt` répondent correctement.
- [ ] Administration `/portail-gestion-js/` : connexion, ajout d'une réalisation avec photo (vérifier qu'elle arrive bien sur Cloudinary), modification, suppression.

### Étape 8 — Connecter un nom de domaine personnalisé
1. Dans Vercel : **Project Settings > Domains > Add** et saisissez votre domaine (ex. `justsecur.com`).
2. Configurez les enregistrements DNS demandés par Vercel chez votre registrar (`A` / `CNAME`).
3. Dans Vercel **Environment Variables**, ajoutez :
   - `CUSTOM_DOMAIN` = `justsecur.com` (ajoute automatiquement `justsecur.com` et `www.justsecur.com` à `ALLOWED_HOSTS` et `CSRF_TRUSTED_ORIGINS`).
4. Redéployez le projet pour activer les variables.

### Étape 9 — Dépannage des erreurs courantes
- **Erreur 500 au premier chargement :** vérifiez dans *Vercel > Logs* que `DATABASE_URL` est bien définie, que `manage.py migrate` a été exécuté contre cette base, et que `SECRET_KEY` ne commence pas par `django-insecure-`.
- **Fichiers statiques manquants (CSS/JS non chargés) :** vérifiez que la *Build Command* dans Vercel exécute bien `python manage.py collectstatic --noinput` et que `DJANGO_SETTINGS_MODULE=config.settings.prod` est défini.
- **Erreur CSRF (403 Forbidden) sur les formulaires ou l'admin :** vérifiez que `CSRF_TRUSTED_ORIGINS` contient bien l'URL exacte avec `https://` (ex. `https://votre-projet.vercel.app,https://votre-domaine.com`).
- **Images absentes ou cassées :** vérifiez que `CLOUDINARY_URL` est bien saisie dans Vercel et que `upload_media_to_cloudinary` a été exécuté après `loaddata`.
