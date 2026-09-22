from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio_pedido, name='inicio_pedido'),
]