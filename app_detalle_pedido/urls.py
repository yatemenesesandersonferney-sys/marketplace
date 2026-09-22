from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio_detalle_pedido, name='inicio_detalle_pedido'),
]