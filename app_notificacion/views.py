from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from app_notificacion.models import Notificacion
from app_usuario.decorators import sesion_requerida


@sesion_requerida
def lista_notificaciones(request):
    notificaciones = Notificacion.objects.filter(Id_usuario=request.user)[:50]
    bases = {
        "Vendedor": "app_vendedor/base.html",
        "Repartidor": "app_repartidor/base.html",
        "Administrador": "app_administrador/base.html",
    }
    base = bases.get(request.user.TD, "app_cliente/base.html")
    if base == bases["Administrador"] and not request.session.get("admin_access_granted"):
        base = "app_cliente/base.html"
    return render(
        request,
        "app_notificacion/lista.html",
        {"notificaciones": notificaciones, "base": base},
    )


@sesion_requerida
def abrir_notificacion(request, id):
    notificacion = get_object_or_404(Notificacion, pk=id, Id_usuario=request.user)
    if not notificacion.Leida:
        notificacion.Leida = True
        notificacion.save(update_fields=("Leida",))
    if notificacion.Enlace and url_has_allowed_host_and_scheme(
        notificacion.Enlace, allowed_hosts={request.get_host()}
    ):
        return redirect(notificacion.Enlace)
    return redirect("notificacion:lista")


@sesion_requerida
@require_POST
def marcar_todas(request):
    Notificacion.objects.filter(Id_usuario=request.user, Leida=False).update(Leida=True)
    return redirect("notificacion:lista")
