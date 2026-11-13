from django.urls import path

from app_usuario import views

app_name = "usuario"

urlpatterns = [
    path("", views.login_view, name="inicio_usuario"),
    path("ingresar/", views.login_view, name="login"),
    path("registro/", views.registro_view, name="registro"),
    path("documentos/<uuid:token>/",views.archivo_privado,name="archivo_privado",),
    path("salir/", views.logout_view, name="logout"),
    path("recuperar/", views.recuperar_contrasena, name="recuperar"),
    path("restablecer/<uidb64>/<token>/",views.restablecer_contrasena,name="restablecer",),
]
