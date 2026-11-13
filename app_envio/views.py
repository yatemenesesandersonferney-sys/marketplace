from django.shortcuts import render

from app_envio.models import Envio
from app_usuario.decorators import rol_requerido


@rol_requerido("Administrador")
def inicio_envio(request):
    envios = (
        Envio.objects.select_related(
            "Id_Pedido", "Id_Pedido__Id_clie__Id_clie", "Id_Repartidor__Id_repar"
        )
        .order_by("-Id_Envio")
    )
    estado = request.GET.get("estado", "")
    if estado in Envio.EstadoEnvio.values:
        envios = envios.filter(Estado_envio=estado)
    return render(
        request,
        "app_envio/inicio.html",
        {"envios": envios[:200], "estado": estado, "estados": Envio.EstadoEnvio.choices},
    )