from app_notificacion.models import Notificacion


def carrito_context(request):
    carrito = request.session.get("carrito", {})
    cantidad = 0
    for valor in carrito.values():
        try:
            cantidad += max(0, int(valor))
        except (TypeError, ValueError):
            continue
    return {"carrito_cantidad": cantidad}


def notificaciones_context(request):
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {}
    pendientes = Notificacion.objects.filter(Id_usuario=request.user, Leida=False)
    return {
        "notificaciones_sin_leer": pendientes.count(),
        "notificaciones_recientes": Notificacion.objects.filter(Id_usuario=request.user)[:6],
    }


BANNER_POR_DEFECTO = "Envío gratis en compras desde $100.000 · Paga en efectivo, tarjeta, transferencia o Nequi"


def banner_context(request):
    from app_administrador.models import Banner

    banner = Banner.objects.filter(Activo=True).first()
    return {"banner_texto": banner.Texto if banner else BANNER_POR_DEFECTO}
