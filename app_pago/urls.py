from django.urls import path

from app_pago import views

app_name = "pago"

urlpatterns = [
    path("", views.inicio_pago, name="inicio"),
]
