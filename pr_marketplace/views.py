from django.shortcuts import render

def inicio_principal(request):
    return render(request, 'pr_marketplace/inicio.html')  