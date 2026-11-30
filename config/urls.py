"""Configuration des URLs principales de JUST SECUR."""
from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from config.sitemaps import ProjectSitemap, SectorSitemap, ServiceSitemap, StaticPagesSitemap
from core.admin_site import justsecur_admin_site
from core.views import robots_txt_view

sitemaps = {
    "pages": StaticPagesSitemap,
    "services": ServiceSitemap,
    "projects": ProjectSitemap,
    "sectors": SectorSitemap,
}

urlpatterns = [
    path("i18n/", include("django.conf.urls.i18n")),
    path(settings.ADMIN_URL, justsecur_admin_site.urls),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="django.contrib.sitemaps.views.sitemap"),
    path("robots.txt", robots_txt_view, name="robots_txt"),
]

urlpatterns += i18n_patterns(
    path("", include("core.urls")),
    path("", include("about.urls")),
    path("", include("services.urls")),
    path("", include("sectors.urls")),
    path("", include("projects.urls")),
    path("", include("contacts.urls")),
    path("", include("faq.urls")),
    prefix_default_language=False,
)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = "core.views.custom_404_view"
handler500 = "core.views.custom_500_view"
