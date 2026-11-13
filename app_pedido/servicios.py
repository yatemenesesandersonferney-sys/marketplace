"""Reglas de negocio del ciclo de vida de un pedido.

Se usan desde las vistas de cliente, vendedor, repartidor y administrador para
que todas apliquen las mismas transiciones, devoluciones de stock y avisos.
"""
from string import ascii_uppercase, digits

from django.db import transaction
from django.db.models import F, Sum
from django.urls import reverse
from django.utils.crypto import get_random_string

from app_detalle_pedido.models import DetallePedido
from app_notificacion.servicios import notificar
from app_pago.models import Pago
from app_pedido.models import EstadoPedido, Pedido
from app_producto.models import Producto
from app_vendedor.models import Vendedor


ETIQUETAS_ESTADO = {
    "Pendiente": "Recibido",
    "Confirmado": "Confirmado",
    "Preparando": "En preparación",
    "Listo": "Listo para despacho",
    "En_camino": "En camino",
    "Entregado": "Entregado",
    "Cancelado": "Cancelado",
}

# Transiciones que puede ejecutar el vendedor sobre sus pedidos.
TRANSICIONES_VENDEDOR = {
    ("Pendiente", "Confirmado"),
    ("Pendiente", "Preparando"),
    ("Pendiente", "Listo"),
    ("Confirmado", "Preparando"),
    ("Confirmado", "Listo"),
    ("Preparando", "Listo"),
    ("Pendiente", "Cancelado"),
    ("Confirmado", "Cancelado"),
}

# El administrador puede además cancelar un pedido que aún no salió.
TRANSICIONES_ADMIN = TRANSICIONES_VENDEDOR | {
    ("Preparando", "Cancelado"),
    ("Listo", "Cancelado"),
}


def generar_codigo_entrega():
    return get_random_string(6, allowed_chars=digits)


def generar_codigo_paquete():
    return get_random_string(6, allowed_chars=ascii_uppercase + digits)


def asegurar_codigo_paquete(envio):
    if not envio.Codigo_paquete:
        envio.Codigo_paquete = generar_codigo_paquete()
        envio.save(update_fields=("Codigo_paquete",))
    return envio.Codigo_paquete


def vendedores_del_pedido(pedido):
    return Vendedor.objects.filter(
        productos__detalles_pedido__Id_pedido=pedido
    ).distinct()


def usuario_cliente(pedido):
    return pedido.Id_clie.Id_clie


def enlace_seguimiento(pedido):
    return reverse("cliente:seguimiento_pedido", args=(pedido.Id_pedido,))


def cambiar_estado(pedido, nuevo_estado, motivo=""):
    """Aplica el cambio de estado y avisa al cliente. Valida la transición antes."""
    if nuevo_estado == EstadoPedido.CANCELADO:
        cancelar_pedido(pedido, motivo)
        return
    pedido.Estado = nuevo_estado
    pedido.save(update_fields=("Estado",))
    notificar(
        usuario_cliente(pedido),
        f"Pedido #{pedido.Id_pedido}: {ETIQUETAS_ESTADO.get(nuevo_estado, nuevo_estado)}",
        f"Tu pedido #{pedido.Id_pedido} cambió a «{ETIQUETAS_ESTADO.get(nuevo_estado, nuevo_estado)}».",
        enlace_seguimiento(pedido),
    )


@transaction.atomic
def cancelar_pedido(pedido, motivo=""):
    """Cancela el pedido, devuelve las unidades al inventario y anula el pago."""
    pedido = Pedido.objects.select_for_update().get(pk=pedido.pk)
    if pedido.Estado == EstadoPedido.CANCELADO:
        return pedido
    for detalle in DetallePedido.objects.filter(Id_pedido=pedido):
        Producto.objects.filter(pk=detalle.Id_producto_id).update(
            Stock=F("Stock") + detalle.Cantidad
        )
    pedido.Estado = EstadoPedido.CANCELADO
    if motivo:
        pedido.Motivo_novedad = motivo
    pedido.save(update_fields=("Estado", "Motivo_novedad"))
    Pago.objects.filter(pk=pedido.Id_pago_id).update(Estado=Pago.EstadoPago.ANULADO)

    texto = f"Tu pedido #{pedido.Id_pedido} fue cancelado."
    if motivo:
        texto += f" Motivo: {motivo}"
    notificar(usuario_cliente(pedido), f"Pedido #{pedido.Id_pedido} cancelado", texto, enlace_seguimiento(pedido))
    for vendedor in vendedores_del_pedido(pedido):
        notificar(
            vendedor.Id_ven,
            f"Pedido #{pedido.Id_pedido} cancelado",
            f"El pedido #{pedido.Id_pedido} fue cancelado y las unidades volvieron a tu inventario.",
            reverse("vendedor:pedidos"),
        )
    return pedido


@transaction.atomic
def reembolsar_pedido(pedido):
    """Marca el pago como reembolsado y descuenta la venta del saldo de cada vendedor."""
    pago = Pago.objects.select_for_update().get(pk=pedido.Id_pago_id)
    if pago.Estado == Pago.EstadoPago.REEMBOLSADO:
        return
    if pedido.Estado == EstadoPedido.ENTREGADO:
        ventas = (
            DetallePedido.objects.filter(Id_pedido=pedido)
            .values("Id_producto__Id_ven_id")
            .annotate(total=Sum("Subtotal"))
        )
        for venta in ventas:
            Vendedor.objects.filter(pk=venta["Id_producto__Id_ven_id"]).update(
                saldo=F("saldo") - venta["total"]
            )
    pago.Estado = Pago.EstadoPago.REEMBOLSADO
    pago.save(update_fields=("Estado",))
