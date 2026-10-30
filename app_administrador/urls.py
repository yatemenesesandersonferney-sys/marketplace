from django.urls import path

from app_administrador import views

app_name = "administrador"

urlpatterns = [
    path("acceso/", views.acceso_administrador, name="acceso"),
    path("", views.inicio_administrador, name="inicio"),
    path("usuario/<int:id>/estado/",views.cambiar_estado_usuario,name="cambiar_estado_usuario",),
    path("vendedor/<int:id>/verificar/",views.verificar_vendedor,name="verificar_vendedor",),
    path("repartidor/<int:id>/verificar/",views.verificar_repartidor,name="verificar_repartidor",),
    path("retiro/<int:id>/resolver/", views.resolver_retiro, name="resolver_retiro"),
    path("pedido/<int:id>/estado/",views.actualizar_estado_pedido,name="actualizar_estado_pedido",),
]