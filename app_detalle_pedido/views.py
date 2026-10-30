from django.shortcuts import get_object_or_404, render

from app_detalle_pedido.models import DetallePedido
from app_pedido.models import Pedido
from app_usuario.decorators import rol_requerido


@rol_requerido("Administrador")
def inicio_detalle_pedido(request, id):
    pedido = get_object_or_404(
        Pedido.objects.select_related("Id_clie__Id_clie", "Id_pago"),
        Id_pedido=id,
    )
    detalles = DetallePedido.objects.filter(Id_pedido=pedido).select_related(
        "Id_producto", "Id_producto__Id_ven"
    )
    return render(
        request,
        "app_detalle_pedido/inicio.html",
        {"pedido": pedido, "detalles": detalles},
    )