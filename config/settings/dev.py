"""
Paramètres de développement local pour JUST SECUR.
"""
from .base import *  # noqa: F401, F403

DEBUG = config("DEBUG", default=True, cast=bool)  # noqa: F405

STORAGES = {
    "default": {
        "BACKEND": DEFAULT_MEDIA_STORAGE_BACKEND,  # noqa: F405
    },
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}
