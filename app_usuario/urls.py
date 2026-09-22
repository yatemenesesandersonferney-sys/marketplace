from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio_usuario, name='inicio_usuario'),
]