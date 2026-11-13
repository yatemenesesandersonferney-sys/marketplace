from django.urls import path

from app_repartidor import views

app_name = "repartidor"

urlpatterns = [
    path("", views.inicio_repartidor, name="inicio"),
    path("perfil/editar/", views.editar_perfil, name="editar_perfil"),
    path("disponibilidad/", views.cambiar_disponibilidad, name="disponibilidad"),
    path("envio/<int:id>/aceptar/", views.aceptar_envio, name="aceptar_envio"),
    path("envio/<int:id>/estado/", views.actualizar_estado_envio, name="actualizar_estado"),
]
