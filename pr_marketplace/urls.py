from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path, include, re_path
from django.views.static import serve
from app_usuario import views as usuario_views
from . import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', usuario_views.login_view, name='login'),
    path('register/', usuario_views.registro_view, name='register'),
    path('logout/', usuario_views.logout_view, name='logout'),
    path('', views.inicio_principal, name='inicio_principal'),
    path('catalogo/', views.inicio_principal, name='catalogo'),
    path('administrador/', include(('app_administrador.urls', 'administrador'), namespace='administrador')),
    path('calificacion/', include(('app_calificacion.urls', 'calificacion'), namespace='calificacion')),
    path('cliente/', include(('app_cliente.urls', 'cliente'), namespace='cliente')),
    path('detalle-pedido/', include(('app_detalle_pedido.urls', 'detalle_pedido'), namespace='detalle_pedido')),
    path('envio/', include(('app_envio.urls', 'envio'), namespace='envio')),
    path('pago/', include(('app_pago.urls', 'pago'), namespace='pago')),
    path('pedido/', include(('app_pedido.urls', 'pedido'), namespace='pedido')),
    path('producto/', include(('app_producto.urls', 'producto'), namespace='producto')),
    path('repartidor/', include(('app_repartidor.urls', 'repartidor'), namespace='repartidor')),
    path('usuario/', include(('app_usuario.urls', 'usuario'), namespace='usuario')),
    path('vendedor/', include(('app_vendedor.urls', 'vendedor'), namespace='vendedor')),
    path('notificaciones/', include(('app_notificacion.urls', 'notificacion'), namespace='notificacion')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif settings.SERVE_MEDIA:
    # Sin Nginx delante, Django entrega los archivos públicos de MEDIA_ROOT.
    urlpatterns += [
        re_path(
            r'^%s(?P<path>.*)$' % settings.MEDIA_URL.lstrip('/'),
            serve,
            {'document_root': settings.MEDIA_ROOT},
        ),
    ]
