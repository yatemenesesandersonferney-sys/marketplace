from django.shortcuts import render

def inicio_repartidor(request):
    return render(request, 'app_repartidor/inicio.html')