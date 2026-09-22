from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio_calificacion, name='inicio_calificacion'),
]