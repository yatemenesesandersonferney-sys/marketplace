from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from django.contrib import messages
from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import Avg, Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import localdate
from django.views.decorators.http import require_POST

from app_calificacion.models import OpinionProducto
from app_detalle_pedido.models import DetallePedido
from app_pedido.models import Pedido
from app_usuario.decorators import rol_requerido
from app_vendedor.forms import EditarNegocioForm, RetiroDineroForm
from app_vendedor.models import RetiroDinero, Vendedor


@rol_requerido("Vendedor")
def inicio_vendedor(request):
    vendedor = get_object_or_404(Vendedor, pk=request.user.pk)
    hoy = localdate()
    fecha_inicio = hoy - timedelta(days=6)
    pedidos = (
        Pedido.objects.filter(detalles__Id_producto__Id_ven=vendedor)
        .select_related("Id_clie__Id_clie")
        .annotate(cantidad_productos=Count("detalles"))
        .order_by("-Fecha", "-Id_pedido")
        .distinct()
    )
    total_ventas = (
        DetallePedido.objects.filter(
            Id_producto__Id_ven=vendedor,
            Id_pedido__Estado="Entregado",
        ).aggregate(total=Sum("Subtotal"))["total"]
        or Decimal("0")
    )
    ventas_por_fecha = {
        row["Id_pedido__Fecha"]: row["total"]
        for row in DetallePedido.objects.filter(
            Id_producto__Id_ven=vendedor,
            Id_pedido__Estado="Entregado",
            Id_pedido__Fecha__gte=fecha_inicio,
            Id_pedido__Fecha__lte=hoy,
        )
        .values("Id_pedido__Fecha")
        .annotate(total=Sum("Subtotal"))
    }
    ventas_7_dias = [
        {
            "fecha": fecha,
            "total": ventas_por_fecha.get(fecha, Decimal("0")),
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
    return render(
        request,
        "app_vendedor/inicio.html",
        {
            "vendedor": vendedor,
            "pedidos": pedidos[:20],
            "total_ventas": total_ventas,
            "ventas_hoy": ventas_por_fecha.get(hoy, Decimal("0")),
            "ventas_7_dias": ventas_7_dias,
            "productos_activos": vendedor.productos.filter(activo=True).count(),
            "calificacion_promedio": OpinionProducto.objects.filter(
                Id_prod__Id_ven=vendedor
            ).aggregate(promedio=Avg("Puntuacion"))["promedio"],
            "pedidos_pendientes": pedidos.filter(Estado="Pendiente").count(),
            "retiros": vendedor.retiros.all()[:5],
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
        },
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            vendedor.Nom_Nego = form.cleaned_data["nombre_negocio"]
            vendedor.Dire_Nego = form.cleaned_data["direccion"]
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
                update_fields=("Nom_Nego", "Dire_Nego", "Foto_Perf")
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
            if monto > Decimal(str(vendedor.saldo)):
                form.add_error("monto", "El monto supera tu saldo disponible.")
            else:
                vendedor.saldo = float(Decimal(str(vendedor.saldo)) - monto)
                vendedor.save(update_fields=("saldo",))
                RetiroDinero.objects.create(
                    vendedor=vendedor,
                    monto=float(monto),
                )
                messages.success(request, "Retiro en proceso.")
                return redirect("vendedor:inicio")
    return render(
        request,
        "app_vendedor/retiro.html",
        {"form": form, "vendedor": vendedor},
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
    transiciones = {
        ("Pendiente", "Preparando"),
        ("Pendiente", "Listo"),
        ("Preparando", "Listo"),
        ("Confirmado", "Listo"),
    }
    if (pedido.Estado, nuevo_estado) not in transiciones:
        messages.error(request, "El pedido no puede avanzar desde su estado actual.")
    elif (
        pedido.detalles.values("Id_producto__Id_ven_id").distinct().count() > 1
    ):
        messages.error(
            request,
            "Este pedido incluye varios vendedores y requiere coordinación administrativa.",
        )
    else:
        pedido.Estado = nuevo_estado
        pedido.save(update_fields=("Estado",))
        mensaje = (
            "El pedido está listo para despacho."
            if nuevo_estado == "Listo"
            else "El pedido está en preparación."
        )
        messages.success(request, mensaje)
    return redirect("vendedor:inicio")
