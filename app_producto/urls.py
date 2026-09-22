from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio_producto, name='inicio_producto'),
]