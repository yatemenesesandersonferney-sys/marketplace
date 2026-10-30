from django.urls import path

from app_vendedor import views

app_name = "vendedor"

urlpatterns = [
    path("", views.inicio_vendedor, name="inicio"),
    path("negocio/editar/", views.editar_negocio, name="editar_negocio"),
    path("finanzas/retiro/", views.solicitar_retiro, name="solicitar_retiro"),
    path("pedido/<int:id>/listo/", views.marcar_pedido_listo, name="marcar_pedido_listo"),
]
