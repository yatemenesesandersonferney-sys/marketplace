from django.shortcuts import render

def inicio_cliente(request):
    return render(request, 'app_cliente/inicio.html')