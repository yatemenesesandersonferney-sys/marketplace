from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio_repartidor, name='inicio_repartidor'),
]