from django.shortcuts import render

def inicio_pedido(request):
    return render(request, 'app_pedido/inicio.html')