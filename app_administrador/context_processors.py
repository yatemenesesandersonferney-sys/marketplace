from app_administrador.models import Banner

BANNER_POR_DEFECTO = "Envío gratis en compras desde $100.000 · Paga en efectivo, tarjeta, transferencia o Nequi"


def banner_context(request):
    banner = Banner.objects.filter(Activo=True).first()
    return {"banner_texto": banner.Texto if banner else BANNER_POR_DEFECTO}
