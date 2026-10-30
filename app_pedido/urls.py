from django.urls import path

from app_pedido import views

app_name = "pedido"

urlpatterns = [
    path("", views.inicio_pedido, name="inicio"),
]