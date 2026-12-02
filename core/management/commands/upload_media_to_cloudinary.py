"""Commande de gestion et vérification des médias sur Cloudinary sans suffixe aléatoire."""
import re
from pathlib import Path

import cloudinary
import cloudinary.api
import cloudinary.exceptions
import cloudinary.uploader
import requests
from django.apps import apps
from django.conf import settings
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError
from django.db.models import FileField

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
SUFFIX_PATTERN = re.compile(r"^(.+)_([a-zA-Z0-9]{6})$")


def get_referenced_media_paths() -> list[str]:
    """Collecte les chemins relatifs triés de tous les fichiers référencés en base de données."""
    paths = set()
    for model in apps.get_models():
        file_fields = [f.name for f in model._meta.get_fields() if isinstance(f, FileField)]
        if not file_fields:
            continue
        for values in model.objects.values_list(*file_fields):
            if not isinstance(values, tuple):
                values = (values,)
            for val in values:
                if val:
                    paths.add(str(val).replace("\\", "/").lstrip("/"))
    return sorted(paths)


def get_cloudinary_prefix() -> str:
    """Retourne le préfixe utilisé par MediaCloudinaryStorage (ex. 'media/')."""
    cfg = getattr(settings, "CLOUDINARY_STORAGE", {}) or {}
    prefix = cfg.get("PREFIX", "media").strip("/")
    return f"{prefix}/" if prefix else ""


def build_cloudinary_target(rel_path: str) -> tuple[str, str]:
    """
    Calcule le (public_id, resource_type) exact attendu par MediaCloudinaryStorage :
    - pour les images (png, jpg, jpeg, webp, svg) : préfixe + chemin relatif sans extension
    - pour les autres fichiers (raw) : préfixe + chemin relatif avec extension
    """
    clean_rel = rel_path.replace("\\", "/").lstrip("/")
    prefix = get_cloudinary_prefix()
    ext = Path(clean_rel).suffix.lower()
    if ext in IMAGE_EXTENSIONS:
        without_ext = clean_rel[: -len(ext)] if ext else clean_rel
        return f"{prefix}{without_ext}", "image"
    return f"{prefix}{clean_rel}", "raw"


def cloudinary_resource_exists(public_id: str, resource_type: str) -> bool:
    """Vérifie l'existence exacte du public_id (sans suffixe) via l'API Cloudinary."""
    try:
        res = cloudinary.api.resource(public_id, resource_type=resource_type)
        return res.get("public_id") == public_id
    except cloudinary.exceptions.NotFound:
        return False


class Command(BaseCommand):
    help = (
        "Envoie les médias locaux vers Cloudinary avec un public_id exact (sans suffixe aléatoire), "
        "vérifie les URLs générées par Django et nettoie les anciens doublons suffixés."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Affiche pour chaque fichier : valeur en base, public_id exact et URL Django sans rien envoyer.",
        )
        parser.add_argument(
            "--overwrite",
            action="store_true",
            help="Force le renvoi vers Cloudinary même si le public_id exact existe déjà.",
        )
        parser.add_argument(
            "--verify",
            action="store_true",
            help="Teste par requête HTTP HEAD chaque URL générée par default_storage.url().",
        )
        parser.add_argument(
            "--cleanup-suffixed",
            action="store_true",
            help=(
                "Liste (simulation par défaut) les ressources Cloudinary suffixées _xxxxxx "
                "dont l'équivalent exact sans suffixe existe."
            ),
        )
        parser.add_argument(
            "--confirm",
            action="store_true",
            help="Confirme la suppression effective lors de --cleanup-suffixed.",
        )

    def _require_cloudinary(self):
        if not getattr(settings, "CLOUDINARY_URL", ""):
            raise CommandError(
                "CLOUDINARY_URL n'est pas définie. Définissez CLOUDINARY_URL dans votre environnement "
                "avant d'exécuter cette opération."
            )

    def _expected_django_url(self, rel_path: str) -> str:
        if getattr(settings, "CLOUDINARY_URL", ""):
            return default_storage.url(rel_path)
        public_id, rtype = build_cloudinary_target(rel_path)
        ext = Path(rel_path).suffix.lower() if rtype == "image" else ""
        return f"https://res.cloudinary.com/<cloud_name>/{rtype}/upload/{public_id}{ext}"

    def _handle_dry_run(self, paths: list[str]):
        self.stdout.write(self.style.MIGRATE_HEADING(f"=== SIMULATION (--dry-run) : {len(paths)} fichier(s) ==="))
        coherent_count = 0
        for rel_path in paths:
            public_id, rtype = build_cloudinary_target(rel_path)
            django_url = self._expected_django_url(rel_path)
            is_coherent = public_id in django_url
            if is_coherent:
                coherent_count += 1
            status_tag = "OK" if is_coherent else "INCOHÉRENT"
            self.stdout.write(
                f"- Base       : {rel_path}\n"
                f"  public_id  : {public_id} (resource_type={rtype})\n"
                f"  URL Django : {django_url} [{status_tag}]"
            )
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Résumé simulation : {coherent_count}/{len(paths)} cohérent(s)."))

    def _handle_verify(self, paths: list[str]):
        self._require_cloudinary()
        self.stdout.write(self.style.MIGRATE_HEADING(f"=== VÉRIFICATION HTTP HEAD : {len(paths)} fichier(s) ==="))
        self.stdout.write(f"{'Fichier':<55} | {'Code':<6} | URL")
        self.stdout.write("-" * 120)

        ok_count = 0
        err_count = 0
        for rel_path in paths:
            url = default_storage.url(rel_path)
            try:
                resp = requests.head(url, allow_redirects=True, timeout=15)
                code = resp.status_code
                if 200 <= code < 300:
                    ok_count += 1
                    style_fn = self.style.SUCCESS
                else:
                    err_count += 1
                    style_fn = self.style.ERROR
                self.stdout.write(style_fn(f"{rel_path:<55} | {code:<6} | {url}"))
            except Exception as exc:
                err_count += 1
                self.stdout.write(self.style.ERROR(f"{rel_path:<55} | ERR    | {url} ({exc})"))

        self.stdout.write("-" * 120)
        summary_style = self.style.SUCCESS if err_count == 0 else self.style.WARNING
        self.stdout.write(summary_style(f"Résumé vérification : {ok_count} OK | {err_count} en erreur."))

    def _handle_cleanup_suffixed(self, confirm: bool):
        self._require_cloudinary()
        prefix = f"{get_cloudinary_prefix()}uploads/"
        mode_label = "SUPPRESSION EFFECTIVE (--confirm)" if confirm else "SIMULATION (ajoutez --confirm pour supprimer)"
        self.stdout.write(self.style.MIGRATE_HEADING(f"=== NETTOYAGE RESSOURCES SUFFIXÉES [{mode_label}] ==="))

        candidates_by_type = {"image": [], "raw": []}
        for rtype in ("image", "raw"):
            all_ids = set()
            next_cursor = None
            while True:
                kwargs = {"type": "upload", "prefix": prefix, "resource_type": rtype, "max_results": 500}
                if next_cursor:
                    kwargs["next_cursor"] = next_cursor
                res = cloudinary.api.resources(**kwargs)
                for item in res.get("resources", []):
                    all_ids.add(item["public_id"])
                next_cursor = res.get("next_cursor")
                if not next_cursor:
                    break

            for pid in sorted(all_ids):
                m = SUFFIX_PATTERN.match(pid)
                if not m:
                    continue
                base_pid = m.group(1)
                if base_pid in all_ids:
                    candidates_by_type[rtype].append((pid, base_pid))

        total = sum(len(v) for v in candidates_by_type.values())
        if total == 0:
            self.stdout.write(self.style.SUCCESS("Aucune ressource suffixée à nettoyer."))
            return

        deleted = 0
        for rtype, pairs in candidates_by_type.items():
            if not pairs:
                continue
            for suffixed_pid, base_pid in pairs:
                action_tag = "SUPPRESSION" if confirm else "SIMULATION"
                self.stdout.write(f"[{action_tag}] ({rtype}) {suffixed_pid}  ->  remplacé par {base_pid}")

            if confirm:
                batch = [p[0] for p in pairs]
                for i in range(0, len(batch), 100):
                    chunk = batch[i : i + 100]
                    cloudinary.api.delete_resources(chunk, resource_type=rtype, invalidate=True)
                    deleted += len(chunk)

        if confirm:
            self.stdout.write(self.style.SUCCESS(f"Résumé nettoyage : {deleted} ressource(s) suffixée(s) supprimée(s)."))
        else:
            self.stdout.write(
                self.style.WARNING(
                    f"Simulation : {total} ressource(s) suffixée(s) détectée(s). "
                    "Relancez avec --cleanup-suffixed --confirm pour les supprimer."
                )
            )

    def _handle_upload(self, paths: list[str], overwrite: bool):
        self._require_cloudinary()
        media_root = Path(settings.MEDIA_ROOT)
        if not media_root.exists():
            raise CommandError(f"Le dossier média local {media_root} est introuvable.")

        cfg = getattr(settings, "CLOUDINARY_STORAGE", {}) or {}
        media_tag = cfg.get("MEDIA_TAG", "media")

        sent_count = 0
        skipped_count = 0
        error_count = 0

        for rel_path in paths:
            file_path = media_root / rel_path
            if not file_path.is_file():
                self.stderr.write(self.style.ERROR(f"[ABSENT LOCAL] {rel_path}"))
                error_count += 1
                continue

            public_id, rtype = build_cloudinary_target(rel_path)
            try:
                if not overwrite and cloudinary_resource_exists(public_id, rtype):
                    self.stdout.write(f"[IGNORÉ] public_id exact déjà présent : {public_id}")
                    skipped_count += 1
                    continue

                with file_path.open("rb") as fh:
                    result = cloudinary.uploader.upload(
                        fh,
                        public_id=public_id,
                        unique_filename=False,
                        overwrite=True,
                        invalidate=True,
                        resource_type=rtype,
                        tags=media_tag,
                    )
                actual_pid = result.get("public_id")
                if actual_pid != public_id:
                    raise RuntimeError(f"public_id obtenu ({actual_pid}) différent de celui attendu ({public_id})")

                self.stdout.write(self.style.SUCCESS(f"[ENVOYÉ] {actual_pid} ({rtype})"))
                sent_count += 1
            except Exception as exc:
                self.stderr.write(self.style.ERROR(f"[ERREUR] {rel_path} ({public_id}) : {exc}"))
                error_count += 1

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                f"Résumé envoi : {sent_count} envoyé(s) | {skipped_count} déjà présent(s) ignoré(s) | {error_count} erreur(s)."
            )
        )

    def handle(self, *args, **options):
        if options["cleanup_suffixed"]:
            self._handle_cleanup_suffixed(confirm=options["confirm"])
            return

        paths = get_referenced_media_paths()
        if not paths:
            self.stdout.write("Aucun fichier média référencé en base de données.")
            return

        if options["dry_run"]:
            self._handle_dry_run(paths)
        elif options["verify"]:
            self._handle_verify(paths)
        else:
            self._handle_upload(paths, overwrite=options["overwrite"])
