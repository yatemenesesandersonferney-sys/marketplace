from django.urls import path

from app_envio import views

app_name = "envio"

urlpatterns = [
    path("", views.inicio_envio, name="inicio"),
]