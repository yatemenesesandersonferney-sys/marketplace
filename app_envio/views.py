from django.shortcuts import render

def inicio_envio(request):
    return render(request, 'app_envio/inicio.html')