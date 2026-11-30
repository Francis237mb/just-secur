from django.urls import path
from sectors import views

app_name = "sectors"

urlpatterns = [
    path("secteurs/", views.sector_list_view, name="list"),
    path("secteurs/<slug:slug>/", views.sector_detail_view, name="detail"),
]
