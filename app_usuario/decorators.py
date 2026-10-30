from functools import wraps
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect
from django.urls import reverse


def rol_requerido(rol):
    def decorar(vista):
        @wraps(vista)
        def protegida(request, *args, **kwargs):
            if rol == "Administrador" and not request.session.get(
                "admin_access_granted"
            ):
                acceso_url = reverse("administrador:acceso")
                query = urlencode({"next": request.get_full_path()})
                return redirect(f"{acceso_url}?{query}")
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if request.user.Estado == "Pendiente":
                messages.error(
                    request,
                    "Tu cuenta está en revisión. Te avisaremos cuando sea aprobada.",
                )
                return redirect("usuario:login")
            if request.user.Estado in ("Bloqueado", "Inactivo"):
                logout(request)
                messages.error(request, "Tu cuenta no está activa.")
                return redirect("usuario:login")
            if request.user.TD != rol:
                messages.error(request, "No tienes permiso para acceder a esta sección.")
                destinos = {
                    "Cliente": "inicio_principal",
                    "Vendedor": "vendedor:inicio",
                    "Repartidor": "repartidor:inicio",
                    "Administrador": "administrador:inicio",
                }
                return redirect(destinos.get(request.user.TD, "inicio_principal"))
            return vista(request, *args, **kwargs)

        return protegida

    return decorar
