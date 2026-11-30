from django.urls import path
from contacts import views

app_name = "contacts"

urlpatterns = [
    path("contact/", views.contact_view, name="contact"),
    path("devis/", views.quote_request_view, name="quote"),
    path("devis/confirmation/<str:reference>/", views.quote_success_view, name="quote_success"),
]
