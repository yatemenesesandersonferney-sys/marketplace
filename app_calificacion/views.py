from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import localdate

from app_calificacion.forms import CalificacionForm
from app_calificacion.models import Calificacion
from app_cliente.models import Cliente
from app_envio.models import Envio
from app_pedido.models import Pedido
from app_usuario.decorators import rol_requerido


@rol_requerido("Administrador")
def inicio_calificacion(request):
    calificaciones = (
        Calificacion.objects.select_related(
            "Id_pedido", "Id_cliente__Id_clie", "Id_repartidor__Id_repar"
        )
        .order_by("-Fecha", "-Id_calificacion")
    )
    return render(
        request,
        "app_calificacion/inicio.html",
        {"calificaciones": calificaciones},
    )


@rol_requerido("Cliente")
def crear_calificacion(request, id):
    cliente = get_object_or_404(Cliente, pk=request.user.pk)
    pedido = get_object_or_404(
        Pedido,
        Id_pedido=id,
        Id_clie=cliente,
        Estado="Entregado",
    )
    envio = get_object_or_404(Envio, Id_Pedido=pedido)
    if envio.Id_Repartidor_id is None:
        messages.error(request, "Este pedido no tiene un repartidor asignado.")
        return redirect("cliente:pedidos")
    if Calificacion.objects.filter(Id_pedido=pedido, Id_cliente=cliente).exists():
        messages.info(request, "Ya calificaste este pedido.")
        return redirect("cliente:pedidos")

    form = CalificacionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        Calificacion.objects.create(
            Puntuacion=form.cleaned_data["Puntuacion"],
            Comentario=form.cleaned_data["Comentario"],
            Fecha=localdate(),
            Id_pedido=pedido,
            Id_cliente=cliente,
            Id_repartidor=envio.Id_Repartidor,
        )
        messages.success(request, "Gracias por calificar tu entrega.")
        return redirect("cliente:pedidos")
    return render(
        request,
        "app_calificacion/formulario.html",
        {"form": form, "pedido": pedido, "repartidor": envio.Id_Repartidor},
    )