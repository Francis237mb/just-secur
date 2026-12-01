"""Utilitaires de validation, redimensionnement et optimisation d'images avec Pillow."""
import os
import re
import uuid
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.utils.deconstruct import deconstructible
from PIL import Image, ImageOps


def validate_uploaded_image(file_obj):
    """Valide l'extension, la taille et l'intégrité réelle d'une image via Pillow."""
    if not file_obj:
        return

    max_mb = getattr(settings, "MAX_IMAGE_UPLOAD_MB", 8)
    if file_obj.size > max_mb * 1024 * 1024:
        raise ValidationError(f"La taille de l'image ne doit pas dépasser {max_mb} Mo.")

    ext = Path(file_obj.name).suffix.lower()
    allowed = getattr(settings, "ALLOWED_IMAGE_EXTENSIONS", [".jpg", ".jpeg", ".png", ".webp"])
    if ext not in allowed:
        raise ValidationError(
            f"Format d'image non autorisé ({ext}). Formats acceptés : {', '.join(allowed)}."
        )

    pos = file_obj.tell() if hasattr(file_obj, "tell") else 0
    try:
        img = Image.open(file_obj)
        img.verify()
    except Exception as exc:
        raise ValidationError("Le fichier fourni n'est pas une image valide ou est corrompu.") from exc
    finally:
        if hasattr(file_obj, "seek"):
            file_obj.seek(pos)


@deconstructible
class SafeUploadPath:
    """Génère un chemin de téléversement sûr sérialisable dans les migrations Django."""

    def __init__(self, subfolder: str):
        self.subfolder = subfolder

    def __call__(self, instance, filename: str) -> str:
        stem = Path(filename).stem
        ext = Path(filename).suffix.lower() or ".webp"
        clean_stem = re.sub(r"[^a-zA-Z0-9_-]", "-", stem).strip("-")[:40] or "image"
        unique_id = uuid.uuid4().hex[:8]
        return os.path.join("uploads", self.subfolder, f"{clean_stem}-{unique_id}{ext}")


safe_upload_path = SafeUploadPath


def optimize_image_field(field_file, max_width=1600, max_height=1200, quality=84, convert_to_webp=True):
    """
    Redimensionne proportionnellement et compresse un ImageFieldFile en place.
    Corrige l'orientation EXIF (indispensable pour les photos prises depuis un smartphone).
    """
    if not field_file or not getattr(field_file, "name", None):
        return
    # Ne traiter que les fichiers nouvellement téléversés (évite de retélécharger depuis Cloudinary lors d'une simple édition de texte)
    if getattr(field_file, "_committed", True):
        return

    # Évite de re-traiter un fichier déjà optimisé ou inexistant en mémoire/disque
    try:
        field_file.open("rb")
        raw_bytes = field_file.read()
        field_file.close()
    except Exception:
        return

    if not raw_bytes:
        return

    try:
        img = Image.open(BytesIO(raw_bytes))
        img = ImageOps.exif_transpose(img)
    except Exception:
        return

    # Préserver la transparence pour PNG/WebP
    has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
    if convert_to_webp:
        target_mode = "RGBA" if has_alpha else "RGB"
        if img.mode != target_mode:
            img = img.convert(target_mode)
        target_format = "WEBP"
        target_ext = ".webp"
    else:
        if has_alpha:
            target_format = "PNG"
            target_ext = ".png"
        else:
            if img.mode != "RGB":
                img = img.convert("RGB")
            target_format = "JPEG"
            target_ext = ".jpg"

    img.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)

    output = BytesIO()
    save_kwargs = {"format": target_format}
    if target_format in ("WEBP", "JPEG"):
        save_kwargs["quality"] = quality
        save_kwargs["optimize"] = True
    if target_format == "WEBP":
        save_kwargs["method"] = 5

    img.save(output, **save_kwargs)
    output.seek(0)

    old_path = Path(field_file.name)
    new_name = str(old_path.with_suffix(target_ext))
    field_file.save(Path(new_name).name, ContentFile(output.read()), save=False)
