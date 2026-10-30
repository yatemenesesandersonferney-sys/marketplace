from django.urls import path

from app_producto import views

app_name = "producto"

urlpatterns = [
    path("", views.inicio_producto, name="inicio"),
    path("nuevo/", views.publicar_producto, name="publicar"),
    path("<int:id>/editar/", views.editar_producto, name="editar"),
    path("<int:id>/publicacion/", views.cambiar_publicacion, name="cambiar_publicacion"),
    path("<int:id>/eliminar/", views.eliminar_producto, name="eliminar"),
]
