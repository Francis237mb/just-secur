from django.urls import path
from projects import views

app_name = "projects"

urlpatterns = [
    path("realisations/", views.project_list_view, name="list"),
    path("realisations/<slug:slug>/", views.project_detail_view, name="detail"),
]
