from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio_administrador, name='inicio_administrador'),
]