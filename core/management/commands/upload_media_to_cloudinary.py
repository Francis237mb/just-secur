"""Commande d'envoi idempotent des médias locaux vers Cloudinary en conservant les chemins relatifs."""
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.files.base import File
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError
from django.db.models import FileField


def get_referenced_media_paths() -> set[str]:
    """Collecte les chemins relatifs de tous les fichiers référencés en base de données."""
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
                    paths.add(str(val).replace("\\", "/"))
    return paths


class Command(BaseCommand):
    help = (
        "Envoie les fichiers médias locaux vers Cloudinary en conservant les mêmes chemins relatifs. "
        "Par défaut, seuls les fichiers actuellement référencés en base sont transférés."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Simule l'envoi et affiche les fichiers qui seraient transférés sans rien envoyer.",
        )
        parser.add_argument(
            "--overwrite",
            action="store_true",
            help="Ré-envoie même les fichiers déjà présents sur Cloudinary.",
        )
        parser.add_argument(
            "--all-uploads",
            action="store_true",
            help="Envoie tous les fichiers de media/uploads/ même s'ils ne sont plus référencés en base.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        overwrite = options["overwrite"]
        all_uploads = options["all_uploads"]

        cloudinary_url = getattr(settings, "CLOUDINARY_URL", "")
        if not cloudinary_url and not dry_run:
            raise CommandError(
                "CLOUDINARY_URL n'est pas définie. Renseignez CLOUDINARY_URL dans votre environnement "
                "avant d'exécuter cette commande (ou utilisez --dry-run pour simuler)."
            )

        media_root = Path(settings.MEDIA_ROOT)
        if not media_root.exists():
            self.stdout.write(self.style.WARNING(f"Le dossier média {media_root} n'existe pas."))
            return

        files_to_process = []
        if all_uploads:
            ignored = {".gitkeep", "credits.json", "thumbs.db", ".ds_store"}
            for file_path in sorted(media_root.rglob("*")):
                if not file_path.is_file() or file_path.name.lower() in ignored:
                    continue
                rel_path = file_path.relative_to(media_root).as_posix()
                if rel_path.startswith("demo_stock/"):
                    continue
                files_to_process.append((file_path, rel_path))
        else:
            for rel_path in sorted(get_referenced_media_paths()):
                file_path = media_root / rel_path
                if file_path.is_file():
                    files_to_process.append((file_path, rel_path))

        if not files_to_process:
            self.stdout.write("Aucun fichier média local à transférer.")
            return

        sent_count = 0
        skipped_count = 0
        error_count = 0

        for file_path, rel_path in files_to_process:
            try:
                if dry_run:
                    self.stdout.write(f"[SIMULATION] Prêt pour envoi : {rel_path}")
                    sent_count += 1
                    continue

                exists = default_storage.exists(rel_path)
                if exists and not overwrite:
                    self.stdout.write(f"[IGNORÉ] Déjà présent : {rel_path}")
                    skipped_count += 1
                    continue

                if exists and overwrite:
                    default_storage.delete(rel_path)

                with file_path.open("rb") as fh:
                    default_storage.save(rel_path, File(fh))
                self.stdout.write(self.style.SUCCESS(f"[ENVOYÉ] {rel_path}"))
                sent_count += 1
            except Exception as exc:
                self.stderr.write(self.style.ERROR(f"[ERREUR] {rel_path} : {exc}"))
                error_count += 1

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS(
                f"Résumé : {sent_count} envoyé(s) | {skipped_count} déjà présent(s) ignoré(s) | {error_count} erreur(s)."
            )
        )
