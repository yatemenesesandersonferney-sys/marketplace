from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from django.contrib import messages
from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import F, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import localdate
from django.views.decorators.http import require_POST

from app_detalle_pedido.models import DetallePedido
from app_envio.models import Envio
from app_repartidor.models import Repartidor
from app_repartidor.forms import EditarPerfilRepartidorForm
from app_usuario.decorators import rol_requerido
from app_vendedor.models import Vendedor


@rol_requerido("Repartidor")
def inicio_repartidor(request):
    repartidor = get_object_or_404(Repartidor, pk=request.user.pk)
    envios = (
        Envio.objects.filter(
            Id_Repartidor=repartidor,
            Estado_envio__in=(
                Envio.EstadoEnvio.REPARTIDOR_ASIGNADO,
                Envio.EstadoEnvio.RECOGIDO,
                Envio.EstadoEnvio.EN_CAMINO,
            ),
        )
        .select_related("Id_Pedido", "Id_Pedido__Id_clie__Id_clie")
        .order_by("-Id_Envio")
    )
    disponibles = (
        Envio.objects.filter(
            Id_Repartidor__isnull=True,
            Estado_envio=Envio.EstadoEnvio.SIN_ASIGNAR,
            Id_Pedido__Estado="Listo",
        )
        .select_related("Id_Pedido")
        .order_by("Id_Envio")
    )
    hoy = localdate()
    inicio_semana = hoy - timedelta(days=hoy.weekday())
    entregas = Envio.objects.filter(
        Id_Repartidor=repartidor,
        Estado_envio=Envio.EstadoEnvio.ENTREGADO,
    )
    ganancias_hoy = (
        entregas.filter(Id_Pedido__Fecha=hoy).aggregate(total=Sum("Costo_Envio"))[
            "total"
        ]
        or 0
    )
    ganancias_semana = (
        entregas.filter(
            Id_Pedido__Fecha__gte=inicio_semana,
            Id_Pedido__Fecha__lte=hoy,
        ).aggregate(total=Sum("Costo_Envio"))["total"]
        or 0
    )
    return render(
        request,
        "app_repartidor/inicio.html",
        {
            "repartidor": repartidor,
            "envios": envios,
            "disponibles": disponibles,
            "historial_entregas": entregas.select_related("Id_Pedido").order_by(
                "-Id_Pedido__Fecha", "-Id_Envio"
            )[:30],
            "ganancias_hoy": ganancias_hoy,
            "ganancias_semana": ganancias_semana,
        },
    )


@rol_requerido("Repartidor")
def editar_perfil(request):
    repartidor = get_object_or_404(Repartidor, pk=request.user.pk)
    form = EditarPerfilRepartidorForm(
        request.POST or None,
        request.FILES or None,
        initial={
            "nombre": request.user.Nombre,
            "telefono": request.user.Telefono,
            "tipo_vehiculo": repartidor.Tipo_Vehi,
            "placa": "" if repartidor.Num_Lice == "N/A" else repartidor.Num_Lice,
        },
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            request.user.Nombre = form.cleaned_data["nombre"]
            request.user.Telefono = form.cleaned_data["telefono"]
            request.user.save(update_fields=("Nombre", "Telefono"))
            repartidor.Tipo_Vehi = form.cleaned_data["tipo_vehiculo"]
            repartidor.Num_Lice = form.cleaned_data.get("placa") or "N/A"
            if form.cleaned_data.get("foto_perfil"):
                image = form.cleaned_data["foto_perfil"]
                name = default_storage.save(
                    f"perfiles/repartidores/{uuid4()}{Path(image.name).suffix.lower()}",
                    image,
                )
                repartidor.Foto_Perfil = default_storage.url(name)
            repartidor.save(
                update_fields=("Tipo_Vehi", "Num_Lice", "Foto_Perfil")
            )
        messages.success(request, "Tu perfil fue actualizado.")
        return redirect("repartidor:inicio")
    return render(
        request,
        "app_repartidor/editar_perfil.html",
        {"form": form, "repartidor": repartidor},
    )


@rol_requerido("Repartidor")
@require_POST
def cambiar_disponibilidad(request):
    repartidor = get_object_or_404(Repartidor, pk=request.user.pk)
    repartidor.disponible = request.POST.get("disponible") == "si"
    repartidor.save(update_fields=("disponible",))
    estado = "disponible" if repartidor.disponible else "no disponible"
    messages.success(request, f"Tu estado ahora es: {estado}.")
    return redirect("repartidor:inicio")


@rol_requerido("Repartidor")
@require_POST
def aceptar_envio(request, id):
    repartidor = get_object_or_404(Repartidor, pk=request.user.pk)
    if not repartidor.disponible or not repartidor.Veri:
        messages.error(request, "Debes estar disponible y verificado para aceptar rutas.")
        return redirect("repartidor:inicio")

    with transaction.atomic():
        asignados = Envio.objects.filter(
            Id_Envio=id,
            Id_Repartidor__isnull=True,
            Estado_envio=Envio.EstadoEnvio.SIN_ASIGNAR,
            Id_Pedido__Estado="Listo",
        ).update(
            Id_Repartidor=repartidor,
            Estado_envio=Envio.EstadoEnvio.REPARTIDOR_ASIGNADO,
        )
    if not asignados:
        messages.error(request, "Este pedido ya fue aceptado o no está disponible.")
        return redirect("repartidor:inicio")

    messages.success(request, f"Aceptaste la ruta del pedido asignado #{id}.")
    return redirect("repartidor:inicio")


@rol_requerido("Repartidor")
@require_POST
def actualizar_estado_envio(request, id):
    repartidor = get_object_or_404(Repartidor, pk=request.user.pk)
    acciones = {
        "recogido": (
            Envio.EstadoEnvio.REPARTIDOR_ASIGNADO,
            Envio.EstadoEnvio.RECOGIDO,
            None,
        ),
        "en_camino": (
            Envio.EstadoEnvio.RECOGIDO,
            Envio.EstadoEnvio.EN_CAMINO,
            "En_camino",
        ),
        "entregado": (
            Envio.EstadoEnvio.EN_CAMINO,
            Envio.EstadoEnvio.ENTREGADO,
            "Entregado",
        ),
    }
    accion = acciones.get(request.POST.get("accion"))
    if accion is None:
        messages.error(request, "La acción no corresponde al estado actual del envío.")
        return redirect("repartidor:inicio")

    with transaction.atomic():
        envio = get_object_or_404(
            Envio.objects.select_for_update().select_related("Id_Pedido"),
            Id_Envio=id,
            Id_Repartidor=repartidor,
        )
        if envio.Estado_envio != accion[0]:
            messages.error(request, "La acción no corresponde al estado actual del envío.")
            return redirect("repartidor:inicio")
        envio.Estado_envio = accion[1]
        envio.save(update_fields=("Estado_envio",))
        if accion[2] is not None:
            envio.Id_Pedido.Estado = accion[2]
            envio.Id_Pedido.save(update_fields=("Estado",))
        if accion[1] == Envio.EstadoEnvio.ENTREGADO:
            repartidor = Repartidor.objects.select_for_update().get(pk=repartidor.pk)
            repartidor.Gana_Totales += envio.Costo_Envio
            repartidor.save(update_fields=("Gana_Totales",))
            ventas = (
                DetallePedido.objects.filter(Id_pedido=envio.Id_Pedido)
                .values("Id_producto__Id_ven_id")
                .annotate(total=Sum("Subtotal"))
            )
            for venta in ventas:
                Vendedor.objects.filter(pk=venta["Id_producto__Id_ven_id"]).update(
                    saldo=F("saldo") + venta["total"]
                )
    messages.success(request, f"Estado del envío actualizado: {envio.get_Estado_envio_display()}.")
    return redirect("repartidor:inicio")
