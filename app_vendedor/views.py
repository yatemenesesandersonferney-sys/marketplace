from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import segno
from django.contrib import messages
from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import Avg, Count, Prefetch, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.safestring import mark_safe
from django.utils.timezone import localdate
from django.views.decorators.http import require_POST

from app_calificacion.models import PuntuacionProducto
from app_detalle_pedido.models import DetallePedido
from app_envio.models import Envio
from app_notificacion.servicios import notificar, notificar_administradores
from app_pedido.models import Pedido
from app_pedido.servicios import (
    ETIQUETAS_ESTADO,
    TRANSICIONES_VENDEDOR,
    asegurar_codigo_paquete,
    cambiar_estado,
)
from app_repartidor.models import Repartidor
from app_usuario.decorators import rol_requerido
from app_vendedor.forms import EditarNegocioForm, RetiroDineroForm
from app_vendedor.models import RetiroDinero, Vendedor


def _pedidos_del_vendedor(vendedor):
    return (
        Pedido.objects.filter(detalles__Id_producto__Id_ven=vendedor)
        .select_related("Id_clie__Id_clie", "envio")
        .prefetch_related(
            Prefetch(
                "detalles",
                queryset=DetallePedido.objects.filter(
                    Id_producto__Id_ven=vendedor
                ).select_related("Id_producto"),
                to_attr="mis_detalles",
            )
        )
        .order_by("-Fecha", "-Id_pedido")
        .distinct()
    )


def _volver(request, por_defecto="vendedor:inicio"):
    destino = request.POST.get("next", "")
    if destino and url_has_allowed_host_and_scheme(
        destino,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(destino)
    return redirect(por_defecto)


@rol_requerido("Vendedor")
def inicio_vendedor(request):
    vendedor = get_object_or_404(Vendedor, pk=request.user.pk)
    hoy = localdate()
    fecha_inicio = hoy - timedelta(days=6)
    pedidos = _pedidos_del_vendedor(vendedor)
    ventas_entregadas = DetallePedido.objects.filter(
        Id_producto__Id_ven=vendedor,
        Id_pedido__Estado="Entregado",
    )
    total_ventas = ventas_entregadas.aggregate(total=Sum("Subtotal"))["total"] or Decimal("0")
    ventas_por_fecha = {
        row["Id_pedido__Fecha"]: row["total"]
        for row in ventas_entregadas.filter(
            Id_pedido__Fecha__gte=fecha_inicio,
            Id_pedido__Fecha__lte=hoy,
        )
        .values("Id_pedido__Fecha")
        .annotate(total=Sum("Subtotal"))
    }
    ventas_7_dias = [
        {
            "fecha": fecha,
            "total": float(ventas_por_fecha.get(fecha) or 0),
        }
        for fecha in (fecha_inicio + timedelta(days=index) for index in range(7))
    ]
    max_ventas_7_dias = max(
        (float(dia["total"]) for dia in ventas_7_dias),
        default=0,
    )
    for dia in ventas_7_dias:
        dia["porcentaje"] = (
            int(float(dia["total"]) * 100 / max_ventas_7_dias)
            if max_ventas_7_dias
            else 0
        )
    mas_vendidos = (
        ventas_entregadas.values("Id_producto__Nom")
        .annotate(unidades=Sum("Cantidad"), total=Sum("Subtotal"))
        .order_by("-unidades")[:5]
    )
    return render(
        request,
        "app_vendedor/inicio.html",
        {
            "vendedor": vendedor,
            "pedidos": pedidos.exclude(Estado__in=("Entregado", "Cancelado"))[:8],
            "total_ventas": total_ventas,
            "ventas_hoy": float(ventas_por_fecha.get(hoy) or 0),
            "ventas_semana": sum(dia["total"] for dia in ventas_7_dias),
            "ventas_7_dias": ventas_7_dias,
            "productos_activos": vendedor.productos.filter(activo=True, moderado=False).count(),
            "productos_sin_stock": vendedor.productos.filter(activo=True, Stock=0).count(),
            "calificacion_promedio": PuntuacionProducto.objects.filter(
                Id_prod__Id_ven=vendedor
            ).aggregate(promedio=Avg("Puntuacion"))["promedio"],
            "pedidos_pendientes": pedidos.filter(Estado="Pendiente").count(),
            "mas_vendidos": mas_vendidos,
            "etiquetas_estado": ETIQUETAS_ESTADO,
        },
    )


@rol_requerido("Vendedor")
def pedidos_vendedor(request):
    vendedor = get_object_or_404(Vendedor, pk=request.user.pk)
    pedidos = _pedidos_del_vendedor(vendedor)
    filtro = request.GET.get("estado", "activos")
    if filtro == "activos":
        pedidos = pedidos.exclude(Estado__in=("Entregado", "Cancelado"))
    elif filtro in ETIQUETAS_ESTADO:
        pedidos = pedidos.filter(Estado=filtro)
    conteos = {
        fila["Estado"]: fila["total"]
        for fila in Pedido.objects.filter(detalles__Id_producto__Id_ven=vendedor)
        .values("Estado")
        .annotate(total=Count("Id_pedido", distinct=True))
    }
    return render(
        request,
        "app_vendedor/pedidos.html",
        {
            "vendedor": vendedor,
            "pedidos": pedidos[:100],
            "filtro": filtro,
            "conteos": conteos,
            "etiquetas_estado": ETIQUETAS_ESTADO,
        },
    )


@rol_requerido("Vendedor")
def editar_negocio(request):
    vendedor = get_object_or_404(Vendedor, pk=request.user.pk)
    form = EditarNegocioForm(
        request.POST or None,
        request.FILES or None,
        initial={
            "nombre_negocio": vendedor.Nom_Nego,
            "direccion": vendedor.Dire_Nego,
            "telefono": request.user.Telefono,
            "banco": vendedor.banco,
            "cuenta_bancaria": vendedor.cuenta_bancaria,
        },
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            vendedor.Nom_Nego = form.cleaned_data["nombre_negocio"]
            vendedor.Dire_Nego = form.cleaned_data["direccion"]
            vendedor.banco = form.cleaned_data.get("banco", "")
            vendedor.cuenta_bancaria = form.cleaned_data.get("cuenta_bancaria", "")
            request.user.Telefono = form.cleaned_data["telefono"]
            request.user.save(update_fields=("Telefono",))
            if form.cleaned_data.get("foto_perfil"):
                image = form.cleaned_data["foto_perfil"]
                name = default_storage.save(
                    f"perfiles/negocios/{uuid4()}{Path(image.name).suffix.lower()}",
                    image,
                )
                vendedor.Foto_Perf = default_storage.url(name)
            vendedor.save(
                update_fields=(
                    "Nom_Nego",
                    "Dire_Nego",
                    "Foto_Perf",
                    "banco",
                    "cuenta_bancaria",
                )
            )
        messages.success(request, "Los datos de tu negocio fueron actualizados.")
        return redirect("vendedor:inicio")
    return render(
        request,
        "app_vendedor/editar_negocio.html",
        {"form": form, "vendedor": vendedor},
    )


@rol_requerido("Vendedor")
def solicitar_retiro(request):
    vendedor = get_object_or_404(Vendedor, pk=request.user.pk)
    form = RetiroDineroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        monto = form.cleaned_data["monto"]
        with transaction.atomic():
            vendedor = Vendedor.objects.select_for_update().get(pk=vendedor.pk)
            if not vendedor.cuenta_bancaria:
                form.add_error(
                    None,
                    "Vincula una cuenta bancaria en «Mi negocio» antes de retirar.",
                )
            elif monto > Decimal(str(vendedor.saldo)):
                form.add_error("monto", "El monto supera tu saldo disponible.")
            else:
                vendedor.saldo = float(Decimal(str(vendedor.saldo)) - monto)
                vendedor.save(update_fields=("saldo",))
                RetiroDinero.objects.create(
                    vendedor=vendedor,
                    monto=float(monto),
                )
                notificar_administradores(
                    "Solicitud de retiro",
                    f"{vendedor.Nom_Nego} solicitó retirar ${monto:,.0f}.".replace(",", "."),
                    reverse("administrador:retiros"),
                )
                messages.success(request, "Retiro en proceso.")
                return redirect("vendedor:solicitar_retiro")
    ventas = DetallePedido.objects.filter(
        Id_producto__Id_ven=vendedor, Id_pedido__Estado="Entregado"
    )
    return render(
        request,
        "app_vendedor/retiro.html",
        {
            "form": form,
            "vendedor": vendedor,
            "retiros": vendedor.retiros.all()[:20],
            "total_vendido": ventas.aggregate(total=Sum("Subtotal"))["total"] or 0,
            "en_proceso": vendedor.retiros.filter(
                estado=RetiroDinero.Estado.PENDIENTE
            ).aggregate(total=Sum("monto"))["total"]
            or 0,
            "retirado": vendedor.retiros.filter(
                estado=RetiroDinero.Estado.APROBADO
            ).aggregate(total=Sum("monto"))["total"]
            or 0,
        },
    )


@rol_requerido("Vendedor")
@require_POST
def marcar_pedido_listo(request, id):
    vendedor = get_object_or_404(Vendedor, pk=request.user.pk)
    pedido = get_object_or_404(
        Pedido.objects.filter(detalles__Id_producto__Id_ven=vendedor).distinct(),
        Id_pedido=id,
    )
    nuevo_estado = request.POST.get("estado", "Listo")
    if (pedido.Estado, nuevo_estado) not in TRANSICIONES_VENDEDOR:
        messages.error(request, "El pedido no puede avanzar desde su estado actual.")
    elif pedido.detalles.values("Id_producto__Id_ven_id").distinct().count() > 1:
        messages.error(
            request,
            "Este pedido incluye varios vendedores y requiere coordinación administrativa.",
        )
    else:
        cambiar_estado(
            pedido,
            nuevo_estado,
            motivo="El vendedor no pudo atender el pedido."
            if nuevo_estado == "Cancelado"
            else "",
        )
        if nuevo_estado == "Listo":
            envio = Envio.objects.filter(Id_Pedido=pedido).first()
            if envio is not None:
                asegurar_codigo_paquete(envio)
            avisar_repartidores(pedido)
        mensajes = {
            "Confirmado": "Pedido confirmado. Ya puedes prepararlo.",
            "Preparando": "El pedido está en preparación.",
            "Listo": "El pedido está listo para despacho.",
            "Cancelado": "El pedido fue cancelado y el stock se restableció.",
        }
        messages.success(request, mensajes[nuevo_estado])
    return _volver(request)


def avisar_repartidores(pedido):
    for repartidor in Repartidor.objects.filter(
        disponible=True, Veri=1, Id_repar__Estado="Activo"
    ).select_related("Id_repar")[:50]:
        notificar(
            repartidor.Id_repar,
            "Nuevo pedido disponible",
            f"El pedido #{pedido.Id_pedido} está listo para recoger.",
            reverse("repartidor:inicio"),
        )


@rol_requerido("Vendedor")
def etiqueta_envio(request, id):
    vendedor = get_object_or_404(Vendedor, pk=request.user.pk)
    pedido = get_object_or_404(
        _pedidos_del_vendedor(vendedor).select_related("Id_clie__Id_clie", "envio"),
        Id_pedido=id,
    )
    if pedido.Estado in ("Pendiente", "Cancelado"):
        messages.error(request, "Confirma el pedido antes de imprimir la etiqueta.")
        return redirect("vendedor:pedidos")
    codigo = asegurar_codigo_paquete(pedido.envio)
    contenido_qr = f"MX|{pedido.Id_pedido}|{codigo}"
    qr_svg = segno.make(contenido_qr, error="m").svg_inline(scale=5, border=1)
    return render(
        request,
        "app_vendedor/etiqueta.html",
        {
            "vendedor": vendedor,
            "pedido": pedido,
            "codigo": codigo,
            "qr_svg": mark_safe(qr_svg),
            "unidades": sum(detalle.Cantidad for detalle in pedido.mis_detalles),
        },
    )
