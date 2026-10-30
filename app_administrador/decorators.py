from functools import wraps
from urllib.parse import urlencode

from django.shortcuts import redirect
from django.urls import reverse


def acceso_administrador_requerido(view):
    @wraps(view)
    def protegida(request, *args, **kwargs):
        if not request.session.get("admin_access_granted"):
            acceso_url = reverse("administrador:acceso")
            query = urlencode({"next": request.get_full_path()})
            return redirect(f"{acceso_url}?{query}")
        return view(request, *args, **kwargs)

    return protegida
