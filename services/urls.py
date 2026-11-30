from django.urls import path
from services import views

app_name = "services"

urlpatterns = [
    path("services/", views.service_list_view, name="list"),
    path("services/<slug:slug>/", views.service_detail_view, name="detail"),
]
