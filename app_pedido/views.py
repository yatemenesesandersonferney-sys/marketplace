from django.shortcuts import render

from app_pedido.models import Pedido
from app_usuario.decorators import rol_requerido


@rol_requerido("Administrador")
def inicio_pedido(request):
    pedidos = (
        Pedido.objects.select_related("Id_clie__Id_clie", "Id_pago")
        .prefetch_related("detalles__Id_producto")
        .order_by("-Fecha", "-Id_pedido")
    )
    estado = request.GET.get("estado")
    if estado in dict(Pedido._meta.get_field("Estado").choices):
        pedidos = pedidos.filter(Estado=estado)
    return render(
        request,
        "app_pedido/inicio.html",
        {"pedidos": pedidos, "estados": Pedido._meta.get_field("Estado").choices},
    )