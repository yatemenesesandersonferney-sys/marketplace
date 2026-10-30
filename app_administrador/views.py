import secrets

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from app_administrador.decorators import acceso_administrador_requerido
from app_pedido.models import Pedido
from app_repartidor.models import Repartidor
from app_vendedor.models import RetiroDinero, Vendedor

Usuario = get_user_model()

MAX_INTENTOS_ACCESO_ADMIN = 5


def acceso_administrador(request):
    if request.session.get("admin_access_granted"):
        return redirect("administrador:inicio")

    if request.method == "POST":
        intentos = request.session.get("admin_access_attempts", 0)
        if intentos >= MAX_INTENTOS_ACCESO_ADMIN:
            messages.error(
                request,
                "Se alcanzó el límite de 5 intentos. El acceso está bloqueado.",
            )
            return render(
                request,
                "app_administrador/acceso.html",
                {"next": request.POST.get("next", request.GET.get("next", ""))},
                status=429,
            )

        clave = request.POST.get("clave", "")
        if secrets.compare_digest(clave, str(settings.ADMIN_ACCESS_CODE)):
            request.session["admin_access_granted"] = True
            request.session.pop("admin_access_attempts", None)
            destino = request.POST.get("next", "")
            if destino and url_has_allowed_host_and_scheme(
                destino,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(destino)
            return redirect("administrador:inicio")

        intentos += 1
        request.session["admin_access_attempts"] = intentos
        if intentos >= MAX_INTENTOS_ACCESO_ADMIN:
            messages.error(
                request,
                "Se alcanzó el límite de 5 intentos. El acceso está bloqueado.",
            )
            return render(
                request,
                "app_administrador/acceso.html",
                {"next": request.POST.get("next", request.GET.get("next", ""))},
                status=429,
            )
        messages.error(request, "La clave de administrador no es correcta.")

    return render(
        request,
        "app_administrador/acceso.html",
        {"next": request.POST.get("next", request.GET.get("next", ""))},
    )


@acceso_administrador_requerido
def inicio_administrador(request):
    return render(
        request,
        "app_administrador/inicio.html",
        {
            "usuarios": Usuario.objects.order_by("-Id_usuario")[:20],
            "pedidos": Pedido.objects.select_related(
                "Id_clie__Id_clie", "Id_pago"
            ).order_by("-Fecha", "-Id_pedido")[:10],
            "vendedores_pendientes_list": Vendedor.objects.filter(verificado=False)[:10],
            "repartidores_pendientes_list": Repartidor.objects.filter(
                Veri=0
            ).select_related("Id_repar")[:10],
            "vendedores_pendientes": Vendedor.objects.filter(verificado=False).count(),
            "repartidores_pendientes": Repartidor.objects.filter(Veri=0).count(),
            "retiros_pendientes": RetiroDinero.objects.filter(
                estado=RetiroDinero.Estado.PENDIENTE
            ).count(),
            "retiros_pendientes_list": RetiroDinero.objects.filter(
                estado=RetiroDinero.Estado.PENDIENTE
            ).select_related("vendedor")[:10],
        },
    )


@acceso_administrador_requerido
@require_POST
def cambiar_estado_usuario(request, id):
    usuario = get_object_or_404(Usuario, pk=id)
    estado = request.POST.get("estado")
    estados_permitidos = {"Activo", "Inactivo", "Bloqueado", "Pendiente"}
    if estado not in estados_permitidos:
        messages.error(request, "El estado solicitado no es válido.")
    elif usuario.pk == request.user.pk and estado != "Activo":
        messages.error(request, "No puedes desactivar tu propia cuenta.")
    else:
        usuario.Estado = estado
        usuario.save(update_fields=("Estado",))
        messages.success(request, f"Estado actualizado para {usuario.Nombre}.")
    return redirect("administrador:inicio")


@acceso_administrador_requerido
@require_POST
def verificar_vendedor(request, id):
    vendedor = get_object_or_404(Vendedor, pk=id)
    vendedor.verificado = request.POST.get("verificado") == "si"
    vendedor.save(update_fields=("verificado",))
    vendedor.Id_ven.Estado = "Activo" if vendedor.verificado else "Pendiente"
    vendedor.Id_ven.save(update_fields=("Estado",))
    messages.success(request, "Verificación del vendedor actualizada.")
    return redirect("administrador:inicio")


@acceso_administrador_requerido
@require_POST
def verificar_repartidor(request, id):
    repartidor = get_object_or_404(Repartidor, pk=id)
    repartidor.Veri = int(request.POST.get("verificado") == "si")
    repartidor.save(update_fields=("Veri",))
    repartidor.Id_repar.Estado = "Activo" if repartidor.Veri else "Pendiente"
    repartidor.Id_repar.save(update_fields=("Estado",))
    messages.success(request, "Verificación del repartidor actualizada.")
    return redirect("administrador:inicio")


@acceso_administrador_requerido
@require_POST
def resolver_retiro(request, id):
    estado = request.POST.get("estado")
    estados_permitidos = {
        RetiroDinero.Estado.APROBADO,
        RetiroDinero.Estado.RECHAZADO,
    }
    if estado not in estados_permitidos:
        messages.error(request, "La resolución solicitada no es válida.")
        return redirect("administrador:inicio")

    with transaction.atomic():
        retiro = get_object_or_404(
            RetiroDinero.objects.select_for_update().select_related("vendedor"),
            pk=id,
        )
        if retiro.estado != RetiroDinero.Estado.PENDIENTE:
            messages.error(request, "Este retiro ya fue resuelto.")
        else:
            retiro.estado = estado
            retiro.save(update_fields=("estado",))
            if estado == RetiroDinero.Estado.RECHAZADO:
                Vendedor.objects.filter(pk=retiro.vendedor_id).update(
                    saldo=F("saldo") + retiro.monto
                )
            messages.success(request, "La solicitud de retiro fue resuelta.")
    return redirect("administrador:inicio")


@acceso_administrador_requerido
@require_POST
def actualizar_estado_pedido(request, id):
    pedido = get_object_or_404(Pedido, pk=id)
    transiciones = {
        ("Pendiente", "Confirmado"),
        ("Pendiente", "Preparando"),
        ("Pendiente", "Listo"),
        ("Pendiente", "Cancelado"),
        ("Confirmado", "Listo"),
        ("Confirmado", "Cancelado"),
        ("Preparando", "Listo"),
        ("Preparando", "Cancelado"),
    }
    nuevo_estado = request.POST.get("estado")
    if (pedido.Estado, nuevo_estado) not in transiciones:
        messages.error(request, "El cambio solicitado no es válido para el estado actual.")
    else:
        pedido.Estado = nuevo_estado
        pedido.save(update_fields=("Estado",))
        messages.success(request, f"Pedido #{pedido.pk} actualizado a {nuevo_estado}.")
    return redirect("administrador:inicio")
