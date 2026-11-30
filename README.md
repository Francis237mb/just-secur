# JUST SECUR — Site Vitrine Professionnel & Administration Django

Site web vitrine dynamique conçu pour **JUST SECUR** (sécurité électronique, protection des biens et des personnes, installations électriques, réseaux informatiques, domotique et énergie de secours).

---

## 1. Caractéristiques principales

- **100 % piloté par la base de données** : textes, images, services, secteurs, réalisations, FAQ, témoignages, coordonnées, horaires, réseaux sociaux, carte et SEO administrables sans toucher au code.
- **Aucune donnée fictive imposée** : les champs non confirmés (téléphone, e-mail, adresse, WhatsApp, réseaux sociaux, carte, équipe, chiffres clés) restent masqués proprement tant qu'ils sont vides.
- **Administration sur mesure en français** :
  - Tableau de bord avec statistiques des demandes (nouvelles, en cours, traitées, sur 7/30 jours, par service) et raccourcis directs.
  - Import multiple de photos de galerie et réordonnancement par glisser-déposer (utilisable depuis smartphone ou ordinateur).
  - Optimisation automatique des images téléversées (correction EXIF smartphone, redimensionnement et compression WebP via Pillow).
  - Bouton d'action en un clic pour **supprimer toutes les données de démonstration**.
  - Groupes de permissions préconfigurés (`Administrateur`, `Éditeur de contenu`, `Commercial`).
- **Sécurité & SEO** : CSRF, XSS, honeypot anti-spam, limitation de débit sur les formulaires publics, limitation des tentatives de connexion admin, URL d'administration non standard (`ADMIN_URL`), en-têtes CSP/HSTS/nosniff, `sitemap.xml`, `robots.txt`, Open Graph, Schema.org (`LocalBusiness`, `Service`), compatibilité `i18n_patterns`.

---

## 2. Installation pas à pas sous Windows

### Prérequis
- Python 3.11+ (testé avec Python 3.14)
- Base de données : **SQLite** (actif par défaut pour démarrer immédiatement) ou **MySQL 8.0+** (pour la mise en production ou usage local MySQL).

### Étapes d'installation

1. **Ouvrir un terminal PowerShell dans le dossier du projet** et activer l'environnement virtuel :
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
   > **Note sur `mysqlclient` sous Windows :** les roues précompilées (`wheel`) s'installent directement via `pip install mysqlclient`. En cas de blocage sur une version spécifique de Python sans roue précompilée, `PyMySQL` est également inclus dans `requirements.txt` et pris en charge automatiquement par `config/__init__.py`.

2. **Configurer le fichier `.env`** :
   Copier `.env.example` vers `.env` puis ajuster les variables :
   - Pour démarrer immédiatement en **SQLite** :
     ```env
     DB_ENGINE=sqlite
     DB_NAME=db.sqlite3
     ```
   - Pour utiliser **MySQL** :
     1. Créer la base MySQL :
        ```sql
        CREATE DATABASE justsecur_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
        ```
     2. Renseigner dans `.env` :
        ```env
        DB_ENGINE=mysql
        DB_NAME=justsecur_db
        DB_USER=root
        DB_PASSWORD=votre_mot_de_passe
        DB_HOST=127.0.0.1
        DB_PORT=3306
        ```

3. **Appliquer les migrations et charger les données initiales** :
   ```powershell
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py seed_demo
   ```

4. **Créer le compte administrateur (superutilisateur)** :
   ```powershell
   .\.venv\Scripts\python.exe manage.py createsuperuser
   ```

5. **Lancer le serveur local** :
   ```powershell
   .\.venv\Scripts\python.exe manage.py runserver
   ```
   - Site public : `http://127.0.0.1:8000/`
   - Administration : `http://127.0.0.1:8000/portail-gestion-js/` (ou la valeur définie dans `ADMIN_URL`).

---

## 3. Guide d'utilisation de l'administration (pour non-développeur)

### A. Publier une réalisation avec photos depuis un téléphone ou un ordinateur
1. Connectez-vous sur `/portail-gestion-js/` depuis votre navigateur mobile ou ordinateur.
2. Sur le tableau de bord, cliquez sur **+ Ajouter une réalisation (photo)** (ou menu *05. Réalisations & Galeries > Réalisations > Ajouter*).
3. Renseignez le **titre**, sélectionnez la **catégorie**, indiquez le **type de prestation**, le **lieu** et la **description**.
4. Dans **Image principale**, choisissez la photo prise avec votre téléphone (un aperçu s'affiche immédiatement).
5. Pour ajouter plusieurs photos d'un coup dans la galerie, utilisez le champ **Importer plusieurs photos de galerie d'un coup** et sélectionnez vos photos.
6. Cochez **Publié** (et **Mettre en avant sur l'accueil** si souhaité), puis cliquez sur **Enregistrer**.
7. Les images sont automatiquement redressées, redimensionnées et optimisées au format WebP. Vous pouvez réordonner les photos de la galerie par glisser-déposer.

### B. Modifier le logo, les coordonnées, les horaires, la carte et WhatsApp
1. Allez dans **01. Configuration & Pages générales > Paramètres généraux du site** (ou bouton **Logo, coordonnées & WhatsApp** sur le tableau de bord).
2. Remplacez le **Logo principal**, le **Favicon**, ou modifiez le **Slogan**.
3. Complétez les champs de coordonnées (`Téléphone`, `E-mail`, `Adresse`, `Horaires`). Tant qu'un champ reste vide, il n'apparaît pas sur le site.
4. Pour activer le **bouton WhatsApp flottant**, saisissez le numéro au format international sans `+` ni espaces (ex. `33612345678`) et personnalisez le message pré-rempli.
5. Pour afficher la carte sur la page Contact, renseignez soit l'**URL d'intégration de carte** (Google Maps / OpenStreetMap), soit les champs **Latitude** et **Longitude**.

### C. Gérer les demandes de devis et messages
1. Menu **06. Demandes, Devis & Contacts** -> *Demandes de devis* ou *Messages de contact*.
2. Changez le **Statut de suivi** (`Nouvelle`, `En cours de traitement`, `Traitée`, `Clôturée`), assignez un responsable et ajoutez des **Notes internes** (chaque modification est historisée automatiquement).
3. Utilisez le menu **Action > Exporter la sélection en CSV** pour ouvrir le suivi dans Excel.

### D. Supprimer toutes les données de démonstration
1. Sur le tableau de bord de l'administration, un bandeau ambre indique le nombre d'éléments de démonstration restants.
2. Cliquez sur **Supprimer toutes les données de démonstration** puis confirmez.
3. Tous les projets, photos, FAQ et témoignages marqués « Démonstration » sont retirés immédiatement, tout en conservant vos propres réalisations et le catalogue de services de base.

---

## 4. Déploiement en production (Linux / Gunicorn / Nginx / HTTPS)

1. Configurer `.env` pour la production :
   ```env
   DJANGO_SETTINGS_MODULE=config.settings.prod
   DEBUG=False
   SECRET_KEY=<cle-aleatoire-longue-unique>
   ALLOWED_HOSTS=justsecur.example,www.justsecur.example
   ADMIN_URL=portail-securise-js-92
   DB_ENGINE=mysql
   SECURE_SSL_REDIRECT=True
   SESSION_COOKIE_SECURE=True
   CSRF_COOKIE_SECURE=True
   SECURE_HSTS_SECONDS=31536000
   EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
   ```
2. Collecter les fichiers statiques et appliquer les migrations :
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   ```
3. Lancer Gunicorn (exemple avec socket Unix ou port interne) :
   ```bash
   gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 3
   ```
4. Configurer Nginx en reverse proxy HTTPS (via Let's Encrypt / Certbot) en servant `/static/` (`staticfiles/`) et `/media/` (`media/`) directement, et en transmettant les requêtes dynamiques à Gunicorn avec les en-têtes `X-Forwarded-Proto https`.
