from django.contrib import admin
from django.urls import path, include
from . import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.inicio_principal, name='inicio_principal'),
    path('administrador/', include('app_administrador.urls')),
    path('calificacion/', include('app_calificacion.urls')),
    path('cliente/', include('app_cliente.urls')),
    path('detalle-pedido/', include('app_detalle_pedido.urls')),
    path('envio/', include('app_envio.urls')),
    path('pedido/', include('app_pedido.urls')),
    path('producto/', include('app_producto.urls')),
    path('repartidor/', include('app_repartidor.urls')),
    path('usuario/', include('app_usuario.urls')),
    path('vendedor/', include('app_vendedor.urls')),
]