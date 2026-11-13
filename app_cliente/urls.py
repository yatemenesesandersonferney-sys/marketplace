from django.urls import path

from app_cliente import views

app_name = "cliente"

urlpatterns = [
    path("", views.inicio_cliente, name="inicio"),
    path("registro/", views.registro_cliente, name="registro"),
    path("producto/<int:id>/", views.detalle_producto, name="detalle_producto"),
    path("pedidos/", views.mis_pedidos, name="pedidos"),
    path("perfil/", views.mi_perfil, name="perfil"),
    path("perfil/editar/", views.editar_perfil, name="editar_perfil"),
    path("carrito/", views.ver_carrito, name="carrito"),
    path(
        "carrito/agregar/<int:id>/",
        views.agregar_carrito,
        name="agregar_carrito",
    ),
    path(
        "carrito/cantidad/<int:id>/<str:accion>/",
        views.cambiar_cantidad,
        name="cambiar_cantidad",
    ),
    path(
        "carrito/eliminar/<int:id>/",
        views.eliminar_carrito,
        name="eliminar_carrito",
    ),
    path("sugerencias/", views.sugerencias_busqueda, name="sugerencias"),
    path("favorito/<int:id>/", views.alternar_favorito, name="favorito"),
    path("pedido/<int:id>/cancelar/", views.cancelar_pedido_cliente, name="cancelar_pedido"),
    path("pedido/<int:id>/reclamo/", views.abrir_reclamo, name="abrir_reclamo"),
    path("pedido/<int:id>/recibido/", views.confirmar_recibido, name="confirmar_recibido"),
    path("producto/<int:id>/reportar/", views.reportar_producto, name="reportar_producto"),
    path("checkout/", views.checkout, name="checkout"),
    path("checkout/confirmar/", views.confirmar_pago, name="confirmar_pago"),
    path(
        "pedido/<int:id>/confirmado/",
        views.pedido_confirmado,
        name="pedido_confirmado",
    ),
    path(
        "pedido/<int:id>/seguimiento/",
        views.seguimiento_pedido,
        name="seguimiento_pedido",
    ),
    path(
        "producto/<int:id>/opinar/",
        views.opinar_producto,
        name="opinar_producto",
    ),
    path(
        "producto/<int:id>/calificar/",
        views.calificar_producto,
        name="calificar_producto",
    ),
]
