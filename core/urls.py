from django.urls import path
from core import views

app_name = "core"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("mentions-legales/", views.legal_notice_view, name="legal"),
    path("politique-de-confidentialite/", views.privacy_policy_view, name="privacy"),
]
