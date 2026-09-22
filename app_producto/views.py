from django.shortcuts import render

def inicio_producto(request):
    return render(request, 'app_producto/inicio.html')