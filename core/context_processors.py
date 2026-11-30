"""Context processor global injectant les paramètres du site JUST SECUR."""
from core.models import SiteSettings


def site_context(request):
    site_settings = SiteSettings.load()
    return {
        "site_settings": site_settings,
    }
