"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.http import HttpResponse

# ============================================================
#  CSS BASE COMPARTIDO
# ============================================================
BASE_CSS = """
<style>
  * { margin:0; padding:0; box-sizing:border-box;
      font-family:'Segoe UI', system-ui, sans-serif; }
  body {
    min-height:100vh; display:flex; justify-content:center;
    align-items:center; padding:20px; overflow:hidden;
    background: radial-gradient(circle at 20% 20%, #1a1a2e, #0f0f1a 60%);
    color:#fff; position:relative;
  }
  /* burbujas animadas de fondo */
  .bubble {
    position:absolute; border-radius:50%; opacity:0.15;
    animation: subir 15s linear infinite;
  }
  @keyframes subir {
    0%   { transform: translateY(100vh) scale(0.5); }
    100% { transform: translateY(-20vh) scale(1.3); }
  }
  .card {
    position:relative; z-index:2;
    text-align:center; padding:60px 70px; border-radius:28px;
    background: rgba(255,255,255,0.05);
    backdrop-filter: blur(22px); -webkit-backdrop-filter: blur(22px);
    border:1px solid rgba(255,255,255,0.12);
    box-shadow: 0 30px 70px rgba(0,0,0,0.6);
    animation: aparecer 0.9s cubic-bezier(.2,.9,.3,1.2) both,
               flotar 5s ease-in-out infinite 1s;
    max-width:600px;
  }
  @keyframes aparecer {
    from { opacity:0; transform: translateY(50px) scale(0.85); }
    to   { opacity:1; transform: translateY(0) scale(1); }
  }
  @keyframes flotar {
    0%,100% { transform: translateY(0); }
    50%     { transform: translateY(-10px); }
  }
  .emoji {
    font-size:5rem; display:block; margin-bottom:15px;
    animation: girar 3s ease-in-out infinite;
    filter: drop-shadow(0 0 25px currentColor);
  }
  @keyframes girar {
    0%,100% { transform: rotate(-8deg) scale(1); }
    50%     { transform: rotate(8deg) scale(1.15); }
  }
  h1 {
    font-size:3rem; margin-bottom:15px; font-weight:800;
    background: linear-gradient(90deg, var(--c1), var(--c2), var(--c1));
    background-size: 200% auto;
    -webkit-background-clip:text; -webkit-text-fill-color:transparent;
    animation: brillo 3s linear infinite;
  }
  @keyframes brillo { to { background-position: 200% center; } }
  .welcome {
    font-size:1.25rem; opacity:0.9; margin-bottom:25px;
    line-height:1.6;
  }
  .bye {
    font-size:1rem; opacity:0.6; font-style:italic;
    padding-top:20px; border-top:1px solid rgba(255,255,255,0.1);
  }
  .linea {
    width:80px; height:4px; margin:20px auto; border-radius:4px;
    background: linear-gradient(90deg, var(--c1), var(--c2));
    animation: crecer 1.2s ease 0.4s both;
  }
  @keyframes crecer { from { width:0; } to { width:80px; } }
  .home {
    display:inline-block; margin-top:25px; padding:12px 32px;
    border-radius:50px; font-weight:600; text-decoration:none;
    background: linear-gradient(90deg, var(--c1), var(--c2));
    color:#fff; transition: 0.3s;
    box-shadow: 0 8px 25px rgba(0,0,0,0.4);
  }
  .home:hover { transform: translateY(-3px) scale(1.05);
                box-shadow: 0 15px 35px var(--c2); }
</style>
"""

# ============================================================
#  FUNCIÓN QUE GENERA LA PÁGINA
# ============================================================
def pagina(nombre, emoji, c1, c2, bienvenida, despedida):
    html = f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
      <meta charset="utf-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>{nombre}</title>
      {BASE_CSS}
      <style>
        :root {{ --c1:{c1}; --c2:{c2}; }}
        body {{ color: var(--c1); }}
      </style>
    </head>
    <body>
      <div class="bubble" style="width:120px;height:120px;background:{c1};left:10%;animation-delay:0s;"></div>
      <div class="bubble" style="width:80px;height:80px;background:{c2};left:75%;animation-delay:3s;"></div>
      <div class="bubble" style="width:160px;height:160px;background:{c1};left:45%;animation-delay:6s;"></div>

      <div class="card">
        <span class="emoji" style="color:{c1}">{emoji}</span>
        <h1>{nombre}</h1>
        <div class="linea"></div>
        <p class="welcome">{bienvenida}</p>
        <p class="bye">👋 {despedida}</p>
        <a href="/" class="home">← Volver al inicio</a>
      </div>
    </body>
    </html>
    """
    return HttpResponse(html)


# ============================================================
#  HOME
# ============================================================
def home(request):
    return HttpResponse("""
    <!DOCTYPE html><html><head><meta charset="utf-8">
    <title>Inicio</title>
    <style>
      body{min-height:100vh;display:flex;justify-content:center;align-items:center;
           background:radial-gradient(circle at 30% 30%,#1a1a2e,#0f0f1a);
           font-family:'Segoe UI',sans-serif;color:#fff;margin:0;}
      .box{text-align:center;padding:60px 80px;border-radius:28px;
           background:rgba(255,255,255,0.05);backdrop-filter:blur(20px);
           border:1px solid rgba(255,255,255,0.12);box-shadow:0 30px 70px rgba(0,0,0,0.6);}
      h1{font-size:3rem;background:linear-gradient(90deg,#ff6ec4,#7873f5,#4ADEDE);
         -webkit-background-clip:text;-webkit-text-fill-color:transparent;
         background-size:200% auto;animation:brillo 3s linear infinite;}
      @keyframes brillo{to{background-position:200% center;}}
      ul{list-style:none;padding:0;margin-top:30px;text-align:left;}
      li{margin:10px 0;}
      a{color:#4ADEDE;text-decoration:none;font-size:1.1rem;transition:0.3s;}
      a:hover{color:#ff6ec4;padding-left:8px;}
    </style></head><body>
      <div class="box">
        <h1>🚀 Panel de Apps</h1>
        <ul>
          <li><a href="/administrador/">👑 app_administrador</a></li>
          <li><a href="/calificacion/">⭐ app_calificación</a></li>
          <li><a href="/cliente/">🛒 app_cliente</a></li>
          <li><a href="/detalle-pedido/">📋 app_detalle_pedido</a></li>
          <li><a href="/envio/">🚚 app_envio</a></li>
          <li><a href="/pedido/">📦 app_pedido</a></li>
          <li><a href="/producto/">🏷️ app_producto</a></li>
          <li><a href="/repartidor/">🛵 app_repartidor</a></li>
          <li><a href="/usuario/">👤 app_usuario</a></li>
          <li><a href="/vendedor/">💼 app_vendedor</a></li>
        </ul>
      </div>
    </body></html>
    """)


# ============================================================
#  URLS
# ============================================================
urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home),

    path('administrador/', lambda r: pagina(
        "Administrador", "👑", "#FFD700", "#FFA500",
        "Bienvenido, <b>jefe supremo</b> del sistema. Aquí controlas todo el imperio. 🏰",
        "¡Que los datos te sean favorables! Hasta la próxima."
    )),

    path('calificacion/', lambda r: pagina(
        "Calificación", "⭐", "#FFC93C", "#FF8C42",
        "Bienvenido al módulo de <b>calificaciones</b>. Aquí las estrellas hablan. 🌟",
        "¡Gracias por calificar! Vuelve pronto."
    )),

    path('cliente/', lambda r: pagina(
        "Cliente", "🛒", "#4ADEDE", "#3B82F6",
        "¡Bienvenido, <b>cliente</b>! Tu carrito te espera con ansias. 🛍️",
        "¡Gracias por tu compra! Te esperamos pronto."
    )),

    path('detalle-pedido/', lambda r: pagina(
        "Detalle Pedido", "📋", "#22D3EE", "#0EA5E9",
        "Bienvenido al <b>detalle de pedidos</b>. Cada línea cuenta una historia. 📖",
        "¡Pedido registrado! Nos vemos en la próxima orden."
    )),

    path('envio/', lambda r: pagina(
        "Envío", "🚚", "#FB923C", "#F97316",
        "Bienvenido al módulo de <b>envíos</b>. ¡Tu paquete va en camino! 📦💨",
        "¡Entrega completada! Gracias por confiar en nosotros."
    )),

    path('pedido/', lambda r: pagina(
        "Pedido", "📦", "#34D399", "#10B981",
        "Bienvenido al corazón del sistema: <b>los pedidos</b>. 💚",
        "¡Pedido gestionado con éxito! Hasta la próxima orden."
    )),

    path('producto/', lambda r: pagina(
        "Producto", "🏷️", "#A78BFA", "#8B5CF6",
        "Bienvenido al catálogo de <b>productos</b>. Aquí todo se vende. 💜",
        "¡Producto registrado! Vuelve a agregar más."
    )),

    path('repartidor/', lambda r: pagina(
        "Repartidor", "🛵", "#F87171", "#EF4444",
        "¡Bienvenido, <b>repartidor</b>! La ciudad te necesita. 🏙️💨",
        "¡Buen viaje! Nos vemos en la próxima entrega."
    )),

    path('usuario/', lambda r: pagina(
        "Usuario", "👤", "#F472B6", "#EC4899",
        "Bienvenido, <b>usuario</b>. Tu cuenta está lista para la acción. 💗",
        "¡Sesión cerrada! Vuelve cuando quieras."
    )),

    path('vendedor/', lambda r: pagina(
        "Vendedor", "💼", "#2DD4BF", "#14B8A6",
        "¡Bienvenido, <b>vendedor</b>! Las ventas te esperan. 💰",
        "¡Buenas ventas! Regresa pronto a vender más."
    )),
]