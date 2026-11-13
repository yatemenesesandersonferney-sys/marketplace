from functools import wraps
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect
from django.urls import reverse


DESTINOS_POR_ROL = {
    "Cliente": "inicio_principal",
    "Vendedor": "vendedor:inicio",
    "Repartidor": "repartidor:inicio",
    "Administrador": "administrador:inicio",
}


def _validar_cuenta(request):
    """Devuelve una redirección si la cuenta no puede usar paneles privados."""
    if not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    if request.user.Estado == "Pendiente":
        messages.error(
            request,
            "Tu cuenta está en revisión. Te avisaremos cuando sea aprobada.",
        )
        logout(request)
        return redirect("usuario:login")
    if request.user.Estado in ("Bloqueado", "Inactivo"):
        logout(request)
        messages.error(request, "Tu cuenta no está activa.")
        return redirect("usuario:login")
    return None


def rol_requerido(rol):
    def decorar(vista):
        @wraps(vista)
        def protegida(request, *args, **kwargs):
            respuesta = _validar_cuenta(request)
            if respuesta is not None:
                return respuesta
            if rol == "Administrador":
                if not request.user.puede_entrar_admin:
                    messages.error(request, "No tienes permiso para acceder a esta sección.")
                    return redirect(DESTINOS_POR_ROL.get(request.user.TD, "inicio_principal"))
                # Segundo factor: la clave privada de administración.
                if not request.session.get("admin_access_granted"):
                    acceso_url = reverse("administrador:acceso")
                    query = urlencode({"next": request.get_full_path()})
                    return redirect(f"{acceso_url}?{query}")
            elif request.user.TD != rol:
                messages.error(request, "No tienes permiso para acceder a esta sección.")
                return redirect(DESTINOS_POR_ROL.get(request.user.TD, "inicio_principal"))
            return vista(request, *args, **kwargs)

        return protegida

    return decorar


def sesion_requerida(vista):
    """Cualquier rol con cuenta activa (por ejemplo, para notificaciones)."""

    @wraps(vista)
    def protegida(request, *args, **kwargs):
        respuesta = _validar_cuenta(request)
        if respuesta is not None:
            return respuesta
        return vista(request, *args, **kwargs)

    return protegida
