from app_cliente.views import catalogo_publico

def inicio_principal(request):
    return catalogo_publico(request)