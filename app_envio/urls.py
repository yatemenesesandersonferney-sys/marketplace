from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio_envio, name='inicio_envio'),
]