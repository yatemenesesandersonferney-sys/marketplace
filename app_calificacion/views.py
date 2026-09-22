from django.shortcuts import render

def inicio_calificacion(request):
    return render(request, 'app_calificacion/inicio.html')