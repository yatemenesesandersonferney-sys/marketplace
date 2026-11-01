from django.urls import path

from . import views

app_name = "administrador"

urlpatterns = [
    path("acceso/", views.acceso_administrador, name="acceso"),
    path("salir/", views.salir_administrador, name="salir"),
    path("", views.inicio_administrador, name="inicio"),
    path("usuarios/", views.usuarios_administrador, name="usuarios"),
    path("usuario/<int:id>/estado/", views.cambiar_estado_usuario, name="cambiar_estado_usuario"),
    path("verificaciones/", views.verificaciones_administrador, name="verificaciones"),
    path("vendedor/<int:id>/verificar/", views.verificar_vendedor, name="verificar_vendedor"),
    path("repartidor/<int:id>/verificar/", views.verificar_repartidor, name="verificar_repartidor"),
    path("moderacion/", views.moderacion_administrador, name="moderacion"),
    path("producto/<int:id>/moderar/", views.moderar_producto, name="moderar_producto"),
    path("disputas/", views.disputas_administrador, name="disputas"),
    path("reclamo/<int:id>/resolver/", views.resolver_reclamo, name="resolver_reclamo"),
    path("retiros/", views.retiros_administrador, name="retiros"),
    path("retiro/<int:id>/resolver/", views.resolver_retiro, name="resolver_retiro"),
    path("pedido/<int:id>/estado/", views.actualizar_estado_pedido, name="actualizar_estado_pedido"),
    path("reportes/", views.reportes_administrador, name="reportes"),
    path("banner/", views.banner_administrador, name="banner"),
    path("reportes/exportar/", views.exportar_reporte, name="exportar_reporte"),
]
