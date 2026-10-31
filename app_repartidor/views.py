from datetime import timedelta
from pathlib import Path
from urllib.parse import quote_plus
from uuid import uuid4

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import Avg, Count, DateField, F, Sum
from django.db.models.functions import Cast, Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.timezone import localdate
from django.views.decorators.http import require_POST

from app_detalle_pedido.models import DetallePedido
from app_envio.models import Envio
from app_notificacion.servicios import notificar, notificar_administradores
from app_pedido.servicios import enlace_seguimiento, vendedores_del_pedido
from app_repartidor.forms import EditarPerfilRepartidorForm
from app_repartidor.models import Repartidor
from app_usuario.decorators import rol_requerido
from app_usuario.forms import validate_registration_image
from app_vendedor.models import Vendedor


MOTIVOS_NOVEDAD = (
    "Cliente ausente",
    "Dirección no encontrada",
    "El cliente rechazó el pedido",
    "Paquete dañado",
    "Otro",
)
ESTADOS_ACTIVOS = (
    Envio.EstadoEnvio.REPARTIDOR_ASIGNADO,
    Envio.EstadoEnvio.RECOGIDO,
    Envio.EstadoEnvio.EN_CAMINO,
    Envio.EstadoEnvio.NOVEDAD,
)


def url_navegacion(direccion):
    return "https://www.google.com/maps/dir/?api=1&destination=" + quote_plus(direccion)


def _fecha_entrega():
    # Las entregas antiguas no tienen Fecha_entrega; se usa la fecha del pedido.
    return Coalesce(
        Cast("Fecha_entrega", output_field=DateField()),
        "Id_Pedido__Fecha",
        output_field=DateField(),
    )


@rol_requerido("Repartidor")
def inicio_repartidor(request):
    repartidor = get_object_or_404(Repartidor, pk=request.user.pk)
    envios = list(
        Envio.objects.filter(Id_Repartidor=repartidor, Estado_envio__in=ESTADOS_ACTIVOS)
        .select_related("Id_Pedido", "Id_Pedido__Id_clie__Id_clie", "Id_Pedido__Id_pago")
        .order_by("-Id_Envio")
    )
    for envio in envios:
        tienda = Vendedor.objects.filter(
            productos__detalles_pedido__Id_pedido=envio.Id_Pedido
        ).first()
        envio.tienda = tienda
        envio.navegar_tienda = url_navegacion(tienda.Dire_Nego) if tienda else ""
        envio.navegar_cliente = url_navegacion(envio.Direccion_Entrega)
        envio.unidades = (
            DetallePedido.objects.filter(Id_pedido=envio.Id_Pedido).aggregate(
                total=Sum("Cantidad")
            )["total"]
            or 0
        )
    disponibles = list(
        Envio.objects.filter(
            Id_Repartidor__isnull=True,
            Estado_envio=Envio.EstadoEnvio.SIN_ASIGNAR,
            Id_Pedido__Estado="Listo",
        )
        .select_related("Id_Pedido")
        .order_by("Id_Envio")
    )
    for envio in disponibles:
        envio.tienda = Vendedor.objects.filter(
            productos__detalles_pedido__Id_pedido=envio.Id_Pedido
        ).first()

    hoy = localdate()
    inicio_semana = hoy - timedelta(days=hoy.weekday())
    entregas = Envio.objects.filter(
        Id_Repartidor=repartidor,
        Estado_envio=Envio.EstadoEnvio.ENTREGADO,
    ).annotate(dia=_fecha_entrega())
    por_dia = {
        fila["dia"]: fila
        for fila in entregas.filter(dia__gte=hoy - timedelta(days=6))
        .values("dia")
        .annotate(total=Sum("Costo_Envio"), cantidad=Count("Id_Envio"))
    }
    ultimos_7_dias = []
    for indice in range(6, -1, -1):
        dia = hoy - timedelta(days=indice)
        fila = por_dia.get(dia, {})
        ultimos_7_dias.append(
            {"fecha": dia, "entregas": fila.get("cantidad", 0), "total": fila.get("total") or 0}
        )
    maximo = max((dia["total"] for dia in ultimos_7_dias), default=0)
    for dia in ultimos_7_dias:
        dia["porcentaje"] = int(dia["total"] * 100 / maximo) if maximo else 0

    return render(
        request,
        "app_repartidor/inicio.html",
        {
            "repartidor": repartidor,
            "envios": envios,
            "disponibles": disponibles,
            "historial_entregas": entregas.select_related("Id_Pedido").order_by(
                "-dia", "-Id_Envio"
            )[:15],
            "ganancias_hoy": entregas.filter(dia=hoy).aggregate(total=Sum("Costo_Envio"))["total"] or 0,
            "ganancias_semana": entregas.filter(dia__gte=inicio_semana).aggregate(
                total=Sum("Costo_Envio")
            )["total"]
            or 0,
            "entregas_totales": entregas.count(),
            "calificacion": repartidor.calificaciones.aggregate(promedio=Avg("Puntuacion"))[
                "promedio"
            ],
            "ultimos_7_dias": ultimos_7_dias,
            "motivos_novedad": MOTIVOS_NOVEDAD,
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

    envio = Envio.objects.select_related("Id_Pedido__Id_clie__Id_clie").get(pk=id)
    notificar(
        envio.Id_Pedido.Id_clie.Id_clie,
        "Repartidor asignado",
        f"{request.user.Nombre} recogerá tu pedido #{envio.Id_Pedido_id}.",
        enlace_seguimiento(envio.Id_Pedido),
    )
    for vendedor in vendedores_del_pedido(envio.Id_Pedido):
        notificar(
            vendedor.Id_ven,
            f"Repartidor en camino a tu tienda",
            f"{request.user.Nombre} recogerá el pedido #{envio.Id_Pedido_id}. "
            "Ten lista la etiqueta.",
            reverse("vendedor:pedidos"),
        )
    messages.success(request, f"Aceptaste la ruta del pedido #{envio.Id_Pedido_id}.")
    return redirect("repartidor:inicio")


def _guardar_foto_entrega(pedido, foto):
    validate_registration_image(foto)
    nombre = default_storage.save(
        f"entregas/{uuid4()}{Path(foto.name).suffix.lower()}", foto
    )
    pedido.Foto_entrega = nombre


@rol_requerido("Repartidor")
@require_POST
def actualizar_estado_envio(request, id):
    repartidor = get_object_or_404(Repartidor, pk=request.user.pk)
    accion = request.POST.get("accion")
    # (estados de origen permitidos, estado final del envío, estado final del pedido)
    acciones = {
        "recogido": (
            (Envio.EstadoEnvio.REPARTIDOR_ASIGNADO,),
            Envio.EstadoEnvio.EN_CAMINO,
            "En_camino",
        ),
        "en_camino": (
            (Envio.EstadoEnvio.RECOGIDO,),
            Envio.EstadoEnvio.EN_CAMINO,
            "En_camino",
        ),
        "entregado": (
            (Envio.EstadoEnvio.EN_CAMINO,),
            Envio.EstadoEnvio.ENTREGADO,
            "Entregado",
        ),
        "novedad": (
            (Envio.EstadoEnvio.RECOGIDO, Envio.EstadoEnvio.EN_CAMINO),
            Envio.EstadoEnvio.NOVEDAD,
            None,
        ),
        "reintentar": (
            (Envio.EstadoEnvio.NOVEDAD,),
            Envio.EstadoEnvio.EN_CAMINO,
            None,
        ),
    }
    if accion not in acciones:
        messages.error(request, "La acción no corresponde al estado actual del envío.")
        return redirect("repartidor:inicio")
    origenes, estado_envio, estado_pedido = acciones[accion]

    with transaction.atomic():
        envio = get_object_or_404(
            Envio.objects.select_for_update().select_related(
                "Id_Pedido", "Id_Pedido__Id_clie__Id_clie"
            ),
            Id_Envio=id,
            Id_Repartidor=repartidor,
        )
        pedido = envio.Id_Pedido
        cliente = pedido.Id_clie.Id_clie
        if envio.Estado_envio not in origenes:
            messages.error(request, "La acción no corresponde al estado actual del envío.")
            return redirect("repartidor:inicio")

        if accion == "recogido":
            codigo = request.POST.get("codigo_paquete", "").strip().upper()
            # El QR de la etiqueta trae "MX|pedido|código"; se acepta escaneado o digitado.
            codigo = codigo.rsplit("|", 1)[-1]
            if envio.Codigo_paquete and codigo != envio.Codigo_paquete:
                messages.error(request, "El código del paquete no coincide con la etiqueta.")
                return redirect("repartidor:inicio")
        elif accion == "entregado":
            if request.POST.get("codigo_entrega", "").strip() != pedido.Codigo_entrega:
                messages.error(request, "El código de entrega no es correcto. Pídeselo al cliente.")
                return redirect("repartidor:inicio")
            if request.FILES.get("foto_entrega"):
                try:
                    _guardar_foto_entrega(pedido, request.FILES["foto_entrega"])
                except ValidationError as error:
                    messages.error(request, error.messages[0])
                    return redirect("repartidor:inicio")
            envio.Fecha_entrega = timezone.now()
        elif accion == "novedad":
            motivo = request.POST.get("motivo", "").strip()
            if motivo not in MOTIVOS_NOVEDAD:
                messages.error(request, "Selecciona el motivo de la novedad.")
                return redirect("repartidor:inicio")
            detalle = request.POST.get("detalle", "").strip()[:300]
            pedido.Motivo_novedad = f"{motivo}. {detalle}".strip()
            envio.Intentos += 1

        envio.Estado_envio = estado_envio
        envio.save(update_fields=("Estado_envio", "Fecha_entrega", "Intentos"))
        if estado_pedido is not None:
            pedido.Estado = estado_pedido
        pedido.save(update_fields=("Estado", "Foto_entrega", "Motivo_novedad"))

        if accion == "entregado":
            Repartidor.objects.filter(pk=repartidor.pk).update(
                Gana_Totales=F("Gana_Totales") + envio.Costo_Envio
            )
            ventas = (
                DetallePedido.objects.filter(Id_pedido=pedido)
                .values("Id_producto__Id_ven_id")
                .annotate(total=Sum("Subtotal"))
            )
            for venta in ventas:
                Vendedor.objects.filter(pk=venta["Id_producto__Id_ven_id"]).update(
                    saldo=F("saldo") + venta["total"]
                )

    enlace = enlace_seguimiento(pedido)
    if accion in ("recogido", "en_camino"):
        notificar(cliente, "Tu pedido va en camino", f"El pedido #{pedido.pk} salió hacia tu dirección.", enlace)
        messages.success(request, "Paquete verificado. Ya puedes navegar hacia el cliente.")
    elif accion == "entregado":
        notificar(
            cliente,
            "Pedido entregado",
            f"Entregamos tu pedido #{pedido.pk}. ¡Califica tu experiencia!",
            enlace,
            correo=True,
        )
        for vendedor in vendedores_del_pedido(pedido):
            notificar(
                vendedor.Id_ven,
                f"Pedido #{pedido.pk} entregado",
                "La venta ya se sumó a tu saldo disponible.",
                reverse("vendedor:solicitar_retiro"),
            )
        messages.success(request, "Entrega completada.")
    elif accion == "novedad":
        notificar(
            cliente,
            "Novedad en tu entrega",
            f"No pudimos entregar el pedido #{pedido.pk}: {pedido.Motivo_novedad} "
            "Programaremos un nuevo intento.",
            enlace,
        )
        notificar_administradores(
            f"Novedad en el pedido #{pedido.pk}",
            f"{request.user.Nombre}: {pedido.Motivo_novedad} (intento {envio.Intentos}).",
            reverse("envio:inicio"),
        )
        messages.success(request, "Novedad reportada. Soporte y el cliente fueron notificados.")
    else:
        messages.success(request, "Reintento de entrega en curso.")
    return redirect("repartidor:inicio")
