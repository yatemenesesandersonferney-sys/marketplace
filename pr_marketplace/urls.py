from django.contrib import admin
from django.urls import path, include
from django.http import HttpResponse

urlpatterns = [
    path('admin/', admin.site.urls),
    
    path('', lambda request: HttpResponse("""
    <!DOCTYPE html><html><head><meta charset="utf-8"><title>Panel Principal</title>
    <style>
      *{margin:0;padding:0;box-sizing:border-box;font-family:'Segoe UI',sans-serif;}
      body{min-height:100vh;display:flex;justify-content:center;align-items:center;
        background:linear-gradient(135deg,#1e1e2f,#0f0f1a);color:#fff;overflow:hidden;}
      .card{text-align:center;padding:50px 60px;border-radius:28px;
        background:rgba(255,255,255,0.05);backdrop-filter:blur(20px);
        border:1px solid rgba(255,255,255,0.1);box-shadow:0 0 50px rgba(0,0,0,0.5);}
      h1{font-size:3rem;margin-bottom:10px;color:#4fd1c5;}
      p{font-size:1.2rem;opacity:0.8;}
    </style></head><body>
      <div class="card">
        <h1>🚀 Sistema Principal</h1>
        <p>Bienvenido al panel central del proyecto.</p>
      </div>
    </body></html>
    """)),

    path('administrador/', include('app_administrador.urls')),
    path('calificacion/', include('app_calificación.urls')),
    path('cliente/', include('app_cliente.urls')),
    path('detalle-pedido/', include('app_detalle_pedido.urls')),
    path('envio/', include('app_envio.urls')),
    path('pedido/', include('app_pedido.urls')),
    path('producto/', include('app_producto.urls')),
    path('repartidor/', include('app_repartidor.urls')),
    path('usuario/', include('app_usuario.urls')),
    path('vendedor/', include('app_vendedor.urls')),
]