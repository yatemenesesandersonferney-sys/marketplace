from django.urls import path
from django.http import HttpResponse

def vista(request):
    return HttpResponse("""
    <!DOCTYPE html><html><head><meta charset="utf-8"><title>Envío</title>
    <style>
      *{margin:0;padding:0;box-sizing:border-box;font-family:'Segoe UI',sans-serif;}
      body{min-height:100vh;display:flex;justify-content:center;align-items:center;
        background:linear-gradient(135deg,#3a1400,#0f0500);color:#fff;overflow:hidden;}
      .card{text-align:center;padding:70px 80px;border-radius:28px;
        background:rgba(251,146,60,0.07);backdrop-filter:blur(20px);
        border:1px solid rgba(251,146,60,0.3);box-shadow:0 0 60px rgba(251,146,60,0.25);
        animation:aparecer 1s ease, flotar 5s ease-in-out infinite;}
      @keyframes aparecer{from{opacity:0;transform:scale(0.85);}to{opacity:1;transform:scale(1);}}
      @keyframes flotar{0%,100%{transform:translateY(0);}50%{transform:translateY(-12px);}}
      .emoji{font-size:5rem;display:block;margin-bottom:15px;
        filter:drop-shadow(0 0 30px orange);animation:viajar 2s ease-in-out infinite;}
      @keyframes viajar{0%,100%{transform:translateX(-15px);}50%{transform:translateX(15px);}}
      h1{font-size:3.2rem;margin-bottom:10px;
        background:linear-gradient(90deg,#FB923C,#F97316,#FB923C);
        background-size:200% auto;-webkit-background-clip:text;-webkit-text-fill-color:transparent;
        animation:brillo 3s linear infinite;}
      @keyframes brillo{to{background-position:200% center;}}
      .linea{width:90px;height:4px;margin:20px auto;border-radius:4px;
        background:linear-gradient(90deg,#FB923C,#F97316);}
      p{font-size:1.2rem;opacity:0.9;margin-bottom:12px;line-height:1.6;}
      .bye{font-style:italic;opacity:0.65;font-size:1rem;
        padding-top:20px;border-top:1px solid rgba(251,146,60,0.2);}
      a{display:inline-block;margin-top:25px;padding:12px 32px;border-radius:50px;
        background:linear-gradient(90deg,#FB923C,#F97316);color:#000;font-weight:700;
        text-decoration:none;transition:.3s;}
      a:hover{transform:scale(1.08);box-shadow:0 0 30px orange;}
    </style></head><body>
      <div class="card">
        <span class="emoji">🚚</span>
        <h1>Envío</h1>
        <div class="linea"></div>
        <p>Bienvenido al módulo de <b>envíos</b>. ¡Tu paquete va en camino! 📦💨</p>
        <p class="bye">👋 ¡Entrega completada! Gracias por confiar en nosotros.</p>
        <a href="/">← Inicio</a>
      </div>
    </body></html>
    """)

urlpatterns = [path('', vista)]