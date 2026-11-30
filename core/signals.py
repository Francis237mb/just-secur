"""Signaux de sécurité et de journalisation pour JUST SECUR."""
import logging
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver
from django.utils import timezone

logger = logging.getLogger("justsecur")


def get_client_ip(request):
    if not request:
        return "0.0.0.0"
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "0.0.0.0")


@receiver(user_login_failed)
def track_failed_login(sender, credentials, request, **kwargs):
    from core.models import LoginAttempt

    ip = get_client_ip(request)
    username = (credentials.get("username") or "")[:150]
    window = getattr(settings, "LOGIN_RATE_LIMIT_WINDOW_SECONDS", 900)
    max_attempts = getattr(settings, "LOGIN_RATE_LIMIT_MAX_ATTEMPTS", 5)

    attempt, _ = LoginAttempt.objects.get_or_create(ip_address=ip, username=username)
    now = timezone.now()
    if attempt.last_attempt_at and (now - attempt.last_attempt_at).total_seconds() > window:
        attempt.attempts = 0
        attempt.locked_until = None

    attempt.attempts += 1
    if attempt.attempts >= max_attempts:
        attempt.locked_until = now + timedelta(seconds=window)
        logger.warning("Blocage temporaire de connexion admin pour IP=%s, utilisateur=%s", ip, username)
    attempt.save()


@receiver(user_logged_in)
def reset_failed_login(sender, request, user, **kwargs):
    from core.models import LoginAttempt

    ip = get_client_ip(request)
    LoginAttempt.objects.filter(ip_address=ip, username=user.get_username()).delete()
