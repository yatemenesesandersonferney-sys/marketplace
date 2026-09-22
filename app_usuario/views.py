from django.shortcuts import render

def inicio_usuario(request):
    return render(request, 'app_usuario/inicio.html')