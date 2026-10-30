from django.urls import path

from app_calificacion import views

app_name = "calificacion"

urlpatterns = [
    path("", views.inicio_calificacion, name="inicio"),
    path("pedido/<int:id>/nueva/", views.crear_calificacion, name="crear"),
]