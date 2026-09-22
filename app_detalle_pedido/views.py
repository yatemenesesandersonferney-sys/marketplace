from django.shortcuts import render

def inicio_detalle_pedido(request):
    return render(request, 'app_detalle_pedido/inicio.html')