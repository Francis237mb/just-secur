"""
Paramètres de production sécurisés pour JUST SECUR (Vercel & hébergement classique).
"""
from decouple import config
from .base import *  # noqa: F401, F403

DEBUG = config("DEBUG", default=False, cast=bool)

if not DEBUG and SECRET_KEY.startswith("django-insecure-"):  # noqa: F405
    raise ValueError("SECRET_KEY de production invalide : définissez une clé secrète forte dans l'environnement.")

STORAGES = {
    "default": {
        "BACKEND": DEFAULT_MEDIA_STORAGE_BACKEND,  # noqa: F405
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

SECURE_SSL_REDIRECT = config("SECURE_SSL_REDIRECT", default=True, cast=bool)
SESSION_COOKIE_SECURE = config("SESSION_COOKIE_SECURE", default=True, cast=bool)
CSRF_COOKIE_SECURE = config("CSRF_COOKIE_SECURE", default=True, cast=bool)
SECURE_HSTS_SECONDS = config("SECURE_HSTS_SECONDS", default=31536000, cast=int)
SECURE_HSTS_INCLUDE_SUBDOMAINS = config("SECURE_HSTS_INCLUDE_SUBDOMAINS", default=True, cast=bool)
SECURE_HSTS_PRELOAD = config("SECURE_HSTS_PRELOAD", default=True, cast=bool)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
