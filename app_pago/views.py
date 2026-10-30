from django.shortcuts import render

from app_pago.models import Pago
from app_usuario.decorators import rol_requerido


@rol_requerido("Administrador")
def inicio_pago(request):
    pagos = Pago.objects.select_related("pedido").order_by("-Fec", "-Id_Pago")
    return render(request, "app_pago/inicio.html", {"pagos": pagos})
