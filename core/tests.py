"""Tests complets de bout en bout pour la plateforme JUST SECUR."""
from io import BytesIO, StringIO
from unittest.mock import MagicMock, patch

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from about.models import TeamMember
from contacts.models import ContactMessage, QuoteRequest
from core.admin_site import purge_all_demo_data
from core.models import KeyFigure, LoginAttempt, SiteSettings
from projects.models import Project, ProjectImage
from services.models import Service
from testimonials.models import Testimonial


def make_test_image(name="test.jpg", fmt="JPEG", size=(800, 600), color=(9, 97, 153)):
    buf = BytesIO()
    img = Image.new("RGB", size, color=color)
    img.save(buf, format=fmt)
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type=f"image/{fmt.lower()}")


class JustSecurSiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo")

    def setUp(self):
        self.client = Client()

    def test_all_public_pages_return_200(self):
        static_routes = [
            reverse("core:home"),
            reverse("about:about"),
            reverse("services:list"),
            reverse("projects:list"),
            reverse("sectors:list"),
            reverse("contacts:contact"),
            reverse("contacts:quote"),
            reverse("faq:list"),
            reverse("core:legal"),
            reverse("core:privacy"),
            "/sitemap.xml",
            "/robots.txt",
        ]
        for url in static_routes:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Échec sur {url}")

        svc = Service.objects.filter(is_published=True).first()
        self.assertIsNotNone(svc)
        self.assertEqual(self.client.get(svc.get_absolute_url()).status_code, 200)

        proj = Project.objects.filter(is_published=True).first()
        self.assertIsNotNone(proj)
        self.assertEqual(self.client.get(proj.get_absolute_url()).status_code, 200)

    def test_custom_404_page(self):
        resp = self.client.get("/page-qui-nexiste-pas-du-tout/")
        self.assertEqual(resp.status_code, 404)
        self.assertContains(resp, "Page introuvable", status_code=404)

    def test_csp_allows_cloudinary_images_and_admin_previews(self):
        home_resp = self.client.get(reverse("core:home"))
        csp = home_resp.headers.get("Content-Security-Policy", "")
        self.assertIn("img-src 'self' data: blob: https://res.cloudinary.com https://*.tile.openstreetmap.org;", csp)

        su = User.objects.create_superuser("csp_admin", "csp@example.com", "StrongPass!2026")
        self.client.force_login(su)
        proj = Project.objects.filter(is_published=True).first()
        with override_settings(CLOUDINARY_URL="cloudinary://123456:secret@moncloudtest"):
            admin_list = self.client.get(reverse("admin:projects_project_changelist"))
            self.assertEqual(admin_list.status_code, 200)
            self.assertIn("https://res.cloudinary.com", admin_list.headers.get("Content-Security-Policy", ""))
            admin_edit = self.client.get(reverse("admin:projects_project_change", args=[proj.pk]))
            self.assertEqual(admin_edit.status_code, 200)
            self.assertContains(admin_edit, "<img")

    def test_conditional_hiding_when_empty(self):
        # Par défaut : aucun chiffre clé, aucun membre d'équipe, demo_mode=False, WhatsApp vide
        home_resp = self.client.get(reverse("core:home"))
        self.assertNotContains(home_resp, "whatsapp-fab")
        self.assertNotContains(home_resp, "La satisfaction de nos clients")
        self.assertNotContains(home_resp, "kpi-strip")

        about_resp = self.client.get(reverse("about:about"))
        self.assertNotContains(about_resp, "Notre équipe")

        contact_resp = self.client.get(reverse("contacts:contact"))
        self.assertNotContains(contact_resp, "<iframe")

        # Activation des champs dans l'administration
        site_cfg = SiteSettings.load()
        site_cfg.whatsapp_number = "33612345678"
        site_cfg.demo_mode = True
        site_cfg.latitude = 48.856614
        site_cfg.longitude = 2.352222
        site_cfg.save()

        KeyFigure.objects.create(value="99%", label="Disponibilité", is_published=True)
        TeamMember.objects.create(full_name="Test Responsable", role="Ingénieur", is_published=True)

        home_resp2 = self.client.get(reverse("core:home"))
        self.assertContains(home_resp2, "https://wa.me/33612345678")
        self.assertContains(home_resp2, "La satisfaction de nos clients")
        self.assertContains(home_resp2, "kpi-strip")

        about_resp2 = self.client.get(reverse("about:about"))
        self.assertContains(about_resp2, "Notre équipe")

        contact_resp2 = self.client.get(reverse("contacts:contact"))
        self.assertContains(contact_resp2, "openstreetmap.org")

    def test_contact_form_valid_and_honeypot_and_validation(self):
        svc = Service.objects.first()
        # Erreur validation champs requis vides
        bad_resp = self.client.post(reverse("contacts:contact"), {"full_name": "", "email": "invalide"})
        self.assertEqual(bad_resp.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)

        # Blocage honeypot
        spam_resp = self.client.post(
            reverse("contacts:contact"),
            {
                "full_name": "Robot Spam",
                "email": "bot@example.com",
                "subject": "Test",
                "message": "Spam",
                "website_url": "http://spam.example",
            },
        )
        self.assertEqual(spam_resp.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)

        # Soumission valide
        ok_resp = self.client.post(
            reverse("contacts:contact"),
            {
                "full_name": "Jean Dupont",
                "company": "Société Test",
                "email": "jean@example.com",
                "phone": "0600000000",
                "subject": "Demande d'information",
                "service": svc.pk,
                "message": "Bonjour, nous souhaitons sécuriser nos locaux.",
            },
        )
        self.assertRedirects(ok_resp, reverse("contacts:contact"))
        self.assertEqual(ContactMessage.objects.count(), 1)
        msg = ContactMessage.objects.first()
        self.assertTrue(msg.reference.startswith("MSG-"))
        self.assertEqual(msg.status, "nouvelle")

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_quote_request_with_attachment_and_invalid_extension(self):
        svc = Service.objects.first()
        # Extension interdite (.exe)
        bad_file = SimpleUploadedFile("malware.exe", b"MZ...", content_type="application/octet-stream")
        bad_resp = self.client.post(
            reverse("contacts:quote"),
            {
                "full_name": "Claire Martin",
                "email": "claire@example.com",
                "phone": "0611223344",
                "service": svc.pk,
                "building_type": "bureau",
                "need_description": "Installation de 8 caméras IP.",
                "attachment": bad_file,
            },
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertEqual(QuoteRequest.objects.count(), 0)

        # Pièce jointe PDF valide
        valid_pdf = SimpleUploadedFile("plan.pdf", b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n", content_type="application/pdf")
        ok_resp = self.client.post(
            reverse("contacts:quote"),
            {
                "full_name": "Claire Martin",
                "company": "Cabinet Martin",
                "email": "claire@example.com",
                "phone": "0611223344",
                "site_city": "Lyon",
                "service": svc.pk,
                "building_type": "bureau",
                "estimated_budget": "1000_5000",
                "availability": "Mardi matin",
                "need_description": "Installation de 8 caméras IP et contrôle d'accès.",
                "attachment": valid_pdf,
            },
        )
        self.assertEqual(QuoteRequest.objects.count(), 1)
        quote = QuoteRequest.objects.first()
        self.assertTrue(quote.reference.startswith("DEV-"))
        self.assertRedirects(ok_resp, reverse("contacts:quote_success", kwargs={"reference": quote.reference}))
        self.assertEqual(len(mail.outbox), 1)  # E-mail confirmation client (notification vide car non configurée)

    def test_admin_security_and_permissions_and_project_upload(self):
        # /admin/ standard non exposé
        self.assertEqual(self.client.get("/admin/").status_code, 404)

        admin_login_url = "/" + settings.ADMIN_URL + "login/"
        self.assertEqual(self.client.get(admin_login_url).status_code, 200)

        # Création d'un superutilisateur et d'un utilisateur Commercial
        su = User.objects.create_superuser("admin_js", "admin@example.com", "StrongPass!2026")
        sales = User.objects.create_user("commercial_js", "sales@example.com", "StrongPass!2026", is_staff=True)
        sales.groups.add(Group.objects.get(name="Commercial"))

        # Test limitation tentatives de connexion
        for _ in range(5):
            self.client.post(admin_login_url, {"username": "admin_js", "password": "wrong"})
        self.assertTrue(LoginAttempt.objects.filter(username="admin_js", locked_until__isnull=False).exists())

        locked_resp = self.client.post(admin_login_url, {"username": "admin_js", "password": "StrongPass!2026"})
        self.assertContains(locked_resp, "Trop de tentatives")

        # Nettoyage blocage et connexion superuser
        LoginAttempt.objects.all().delete()
        self.client.force_login(su)
        dash_resp = self.client.get("/" + settings.ADMIN_URL)
        self.assertEqual(dash_resp.status_code, 200)
        self.assertContains(dash_resp, "Supprimer toutes les données de démonstration")

        # Ajout d'une réalisation avec import multiple de photos via l'admin
        cat = Project.objects.first().category
        img1 = make_test_image("photo1.jpg")
        img2 = make_test_image("photo2.png", fmt="PNG")
        img3 = make_test_image("photo3.jpg")

        add_url = reverse("admin:projects_project_add")
        post_data = {
            "title": "Installation réelle client test",
            "slug": "installation-reelle-client-test",
            "category": cat.pk,
            "prestation_type": "Vidéosurveillance HD",
            "location": "Site test",
            "description": "Description complète de l'installation test.",
            "main_image": img1,
            "bulk_gallery_images": [img2, img3],
            "is_featured": "on",
            "is_published": "on",
            "display_order": 1,
            "gallery_images-TOTAL_FORMS": "0",
            "gallery_images-INITIAL_FORMS": "0",
            "gallery_images-MIN_NUM_FORMS": "0",
            "gallery_images-MAX_NUM_FORMS": "1000",
        }
        create_resp = self.client.post(add_url, post_data)
        self.assertEqual(create_resp.status_code, 302)
        new_proj = Project.objects.get(slug="installation-reelle-client-test")
        self.assertTrue(new_proj.main_image.name.endswith(".webp"))
        self.assertEqual(ProjectImage.objects.filter(project=new_proj).count(), 2)

        # Vérifier que le profil Commercial voit les devis mais pas les paramètres du site
        self.client.force_login(sales)
        self.assertEqual(self.client.get(reverse("admin:contacts_quoterequest_changelist")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:core_sitesettings_changelist")).status_code, 403)

        # Purge des données de démonstration : supprime les projets démo, garde la réalisation réelle et les services de base
        total_deleted, _ = purge_all_demo_data()
        self.assertGreater(total_deleted, 0)
        self.assertTrue(Project.objects.filter(slug="installation-reelle-client-test").exists())
        self.assertFalse(Project.objects.filter(is_demo=True).exists())
        self.assertFalse(Testimonial.objects.filter(is_demo=True).exists())
        self.assertGreaterEqual(Service.objects.count(), 9)

    def test_cloudinary_upload_command_modes(self):
        from core.management.commands.upload_media_to_cloudinary import build_cloudinary_target

        self.assertEqual(
            build_cloudinary_target("uploads/branding/just-secur-logo-14feabcb-5ef25dc4.png"),
            ("media/uploads/branding/just-secur-logo-14feabcb-5ef25dc4", "image"),
        )
        self.assertEqual(
            build_cloudinary_target("uploads/services/cctv.webp"),
            ("media/uploads/services/cctv", "image"),
        )
        self.assertEqual(
            build_cloudinary_target("uploads/quotes/2026/12/plan.pdf"),
            ("media/uploads/quotes/2026/12/plan.pdf", "raw"),
        )

        # --dry-run
        out = StringIO()
        call_command("upload_media_to_cloudinary", "--dry-run", stdout=out)
        self.assertIn("Résumé simulation", out.getvalue())

        # Envoi simulé avec vérification des paramètres exacts (unique_filename=False, overwrite=True, invalidate=True)
        with override_settings(CLOUDINARY_URL="cloudinary://123456:secret@moncloudtest"), \
             patch("core.management.commands.upload_media_to_cloudinary.cloudinary_resource_exists", return_value=False), \
             patch("core.management.commands.upload_media_to_cloudinary.cloudinary.uploader.upload") as mock_upload:
            mock_upload.side_effect = lambda fh, **kw: {"public_id": kw["public_id"]}
            up_out = StringIO()
            call_command("upload_media_to_cloudinary", "--overwrite", stdout=up_out)
            self.assertTrue(mock_upload.called)
            first_kwargs = mock_upload.call_args_list[0].kwargs
            self.assertFalse(first_kwargs["unique_filename"])
            self.assertTrue(first_kwargs["overwrite"])
            self.assertTrue(first_kwargs["invalidate"])
            self.assertTrue(first_kwargs["public_id"].startswith("media/uploads/"))

        # --verify (HEAD)
        fake_resp = MagicMock(status_code=200)
        with override_settings(CLOUDINARY_URL="cloudinary://123456:secret@moncloudtest"), \
             patch("core.management.commands.upload_media_to_cloudinary.requests.head", return_value=fake_resp):
            ver_out = StringIO()
            call_command("upload_media_to_cloudinary", "--verify", stdout=ver_out)
            self.assertIn("en erreur", ver_out.getvalue())
            self.assertIn("0 en erreur", ver_out.getvalue())

        # --cleanup-suffixed (simulation puis --confirm)
        fake_resources = {
            "resources": [
                {"public_id": "media/uploads/branding/logo"},
                {"public_id": "media/uploads/branding/logo_izvtfp"},
            ]
        }
        with override_settings(CLOUDINARY_URL="cloudinary://123456:secret@moncloudtest"), \
             patch("core.management.commands.upload_media_to_cloudinary.cloudinary.api.resources", side_effect=[fake_resources, {"resources": []}]), \
             patch("core.management.commands.upload_media_to_cloudinary.cloudinary.api.delete_resources") as mock_del:
            clean_sim = StringIO()
            call_command("upload_media_to_cloudinary", "--cleanup-suffixed", stdout=clean_sim)
            mock_del.assert_not_called()
            self.assertIn("logo_izvtfp", clean_sim.getvalue())

        with override_settings(CLOUDINARY_URL="cloudinary://123456:secret@moncloudtest"), \
             patch("core.management.commands.upload_media_to_cloudinary.cloudinary.api.resources", side_effect=[fake_resources, {"resources": []}]), \
             patch("core.management.commands.upload_media_to_cloudinary.cloudinary.api.delete_resources") as mock_del:
            clean_ok = StringIO()
            call_command("upload_media_to_cloudinary", "--cleanup-suffixed", "--confirm", stdout=clean_ok)
            mock_del.assert_called_once_with(["media/uploads/branding/logo_izvtfp"], resource_type="image", invalidate=True)
