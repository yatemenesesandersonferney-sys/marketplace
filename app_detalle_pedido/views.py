from django.shortcuts import get_object_or_404, render

from app_detalle_pedido.models import DetallePedido
from app_pedido.models import Pedido
from app_pedido.servicios import TRANSICIONES_ADMIN
from app_usuario.decorators import rol_requerido


@rol_requerido("Administrador")
def inicio_detalle_pedido(request, id):
    pedido = get_object_or_404(
        Pedido.objects.select_related(
            "Id_clie__Id_clie", "Id_pago", "envio", "envio__Id_Repartidor__Id_repar"
        ),
        Id_pedido=id,
    )
    orden = ("Confirmado", "Preparando", "Listo", "Cancelado")
    acciones = [
        destino
        for destino in orden
        if (pedido.Estado, destino) in TRANSICIONES_ADMIN
    ]
    detalles = DetallePedido.objects.filter(Id_pedido=pedido).select_related(
        "Id_producto", "Id_producto__Id_ven"
    )
    return render(
        request,
        "app_detalle_pedido/inicio.html",
        {"pedido": pedido, "detalles": detalles, "acciones": acciones},
    )