from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio_vendedor, name='inicio_vendedor'),
]