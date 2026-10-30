from django.urls import path

from app_detalle_pedido import views

app_name = "detalle_pedido"

urlpatterns = [
    path("<int:id>/", views.inicio_detalle_pedido, name="inicio"),
]