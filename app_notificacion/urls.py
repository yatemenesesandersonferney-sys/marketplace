from django.urls import path

from . import views

app_name = "notificacion"

urlpatterns = [
    path("", views.lista_notificaciones, name="lista"),
    path("<int:id>/", views.abrir_notificacion, name="abrir"),
    path("leidas/", views.marcar_todas, name="marcar_todas"),
]
