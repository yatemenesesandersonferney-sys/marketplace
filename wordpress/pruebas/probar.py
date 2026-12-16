"""Recorre MarketExpress en WordPress con los 15 casos de prueba del documento (CP-01 a CP-15)."""
import html
import http.cookiejar
import io
import json
import os
import re
import secrets
import subprocess
import threading
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

B = "http://localhost/web/wp/wordpress"
P = "/web/wp/wordpress"
FOTO = Path(r"C:/xampp/htdocs/web/wp/wordpress/wp-content/plugins/marketexpress/datos/fotos/cama-acolchada-para-mascota.jpg").read_bytes()
MARCA = secrets.token_hex(3)
CLAVE_ADMIN = os.environ["MX_CLAVE_ADMIN"]  # la clave del panel; nunca se escribe en este archivo
fallos = []


def sql(q):
    r = subprocess.run([r"C:/xampp/mysql/bin/mysql.exe", "-u", "root", "myvoley", "-N", "--default-character-set=utf8mb4", "-e", q], capture_output=True)
    assert r.returncode == 0, r.stderr.decode()
    return r.stdout.decode("utf-8").replace("\r", "").strip()


class Persona:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.codigo, self.url, self.html = 0, "", ""

    def _ir(self, req):
        try:
            r = self.op.open(req, timeout=90)
        except urllib.error.HTTPError as e:
            r = e
        self.codigo, self.url, self.crudo, self.tipo = r.status, r.geturl().replace(B, ""), r.read(), r.headers.get("Content-Type", "")
        self.html = html.unescape(self.crudo.decode("utf-8", "replace"))
        if self.codigo >= 500 or "Fatal error" in self.html or "Warning</b>" in self.html or "Deprecated</b>" in self.html:
            fallos.append(f"ERROR {self.codigo} en {self.url}")
        return self

    def ver(self, ruta):
        return self._ir(B + ruta)

    def csrf(self):
        m = re.search(r'name="csrfmiddlewaretoken" value="([0-9a-f]+)"', self.html)
        return m.group(1) if m else ""

    def enviar(self, ruta, datos=None, archivos=None, desde=None):
        if desde or not self.csrf():
            self.ver(desde or "/")
        datos = dict(datos or {}, csrfmiddlewaretoken=self.csrf())
        if archivos is None:
            return self._ir(urllib.request.Request(B + ruta, urllib.parse.urlencode(datos).encode()))
        lim = "x" + secrets.token_hex(8)
        cuerpo = b""
        for k, v in datos.items():
            cuerpo += f'--{lim}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k, (nombre, contenido) in archivos.items():
            cuerpo += f'--{lim}\r\nContent-Disposition: form-data; name="{k}"; filename="{nombre}"\r\nContent-Type: image/jpeg\r\n\r\n'.encode() + contenido + b"\r\n"
        cuerpo += f"--{lim}--\r\n".encode()
        return self._ir(urllib.request.Request(B + ruta, cuerpo, {"Content-Type": f"multipart/form-data; boundary={lim}"}))

    def avisos(self):
        return " | ".join(re.sub(r"<[^>]+>", "", t).strip() for t in re.findall(r'<div class="toast .*?</span>', self.html, re.S))


def ok(nombre, condicion, detalle=""):
    print(("  OK    " if condicion else "  FALLA ") + nombre + ("" if condicion else f"   -> {detalle}"))
    if not condicion:
        fallos.append(nombre)


def cuenta(rol):
    return f"prueba-{rol}-{MARCA}@example.com", "Mx!" + secrets.token_urlsafe(9)


# ---------------------------------------------------------------- Registro y acceso
print("Registro y acceso")
cli, ven, rep, otro, adm = (Persona() for _ in range(5))
c_mail, c_clave = cuenta("cliente")
base = dict(nombre="Clara Cliente", telefono="300 111 2233", correo=c_mail, direccion="Calle 5 # 10-20, Centro", role="cliente")
cli.enviar("/register/", dict(base, contrasena="12345678"), desde="/register/")
ok("Rechaza contraseñas comunes o numéricas", "completamente numérica" in cli.html and "demasiado común" in cli.html)
cli.enviar("/register/", dict(base, contrasena=c_clave, telefono="123"), desde="/register/")
ok("Rechaza celulares no colombianos", "celular colombiano válido" in cli.html)
cli.enviar("/register/", dict(base, contrasena=c_clave), desde="/register/")
ok("CP-01 Registro de cliente: cuenta activa y sesión iniciada", "¡Bienvenido, Clara Cliente!" in cli.avisos() and cli.url == "/", cli.url + cli.avisos())
x = Persona()
x.enviar("/register/", dict(base, contrasena=c_clave), desde="/register/")
ok("No permite repetir el correo", "Ya existe una cuenta con este correo." in x.html)

v_mail, v_clave = cuenta("vendedor")
dv = dict(role="vendedor", nombre_negocio="Tienda de Prueba", nit_rut="900123456-7", calle="Calle 10", numero="12-34", ciudad="Popayán", telefono="3002223344", correo=v_mail, contrasena=v_clave)
ven.enviar("/register/", dv, {}, desde="/register/?role=vendedor")
ok("El vendedor debe adjuntar el RUT", "Este campo es obligatorio." in ven.html)
ven.enviar("/register/", dv, {"rut_imagen": ("rut.jpg", b"<?php echo 1;")}, desde="/register/?role=vendedor")
ok("Rechaza archivos que no son imagen", "no es una imagen válida" in ven.html)
ven.enviar("/register/", dv, {"rut_imagen": ("rut.jpg", FOTO)}, desde="/register/?role=vendedor")
ok("Registro de vendedor queda en revisión", "Documentos recibidos" in ven.avisos(), ven.avisos())
ven.enviar("/login/", dict(correo=v_mail, contrasena=v_clave), desde="/login/")
ok("Una cuenta pendiente no puede entrar", "Tu cuenta está en revisión" in ven.avisos(), ven.avisos())

r_mail, r_clave = cuenta("repartidor")
dr = dict(role="repartidor", nombre="Raúl Repartidor", telefono="3003334455", correo=r_mail, contrasena=r_clave, tipo_vehiculo="moto", placa="")
rep.enviar("/register/", dr, {"documento_imagen": ("cc.jpg", FOTO)}, desde="/register/?role=repartidor")
ok("Moto exige placa, licencia y SOAT", "La placa es obligatoria" in rep.html and rep.html.count("obligatorio para motos y carros") == 2)
rep.enviar("/register/", dict(dr, placa="ABC12D"), {k: ("d.jpg", FOTO) for k in ("documento_imagen", "licencia_imagen", "soat_imagen")}, desde="/register/?role=repartidor")
ok("Registro de repartidor queda en revisión", "Documentos recibidos" in rep.avisos(), rep.avisos())

# ---------------------------------------------------------------- Clave de administrador
print("Administrador")
o_mail, o_clave = cuenta("admin")
otro.enviar("/register/", dict(base, correo=o_mail, telefono="3009998877", contrasena=o_clave, nombre="Ana Admin"), desde="/register/")
for _ in range(5):
    otro.enviar("/administrador/acceso/", dict(clave="00000"), desde="/administrador/acceso/")
ok("CP-12 Clave incorrecta 5 veces bloquea el acceso", otro.codigo == 429 and "límite de 5 intentos" in otro.avisos(), f"{otro.codigo} {otro.avisos()}")
otro.enviar("/administrador/acceso/", dict(clave=CLAVE_ADMIN), desde="/administrador/acceso/")
ok("CP-12 Sigue bloqueado aunque luego escriba la clave correcta", otro.codigo == 429)
adm.enviar("/login/", dict(correo="3009998877", contrasena=o_clave), desde="/login/")
ok("Inicio de sesión con celular", "¡Bienvenido, Ana Admin!" in adm.avisos(), adm.avisos())
adm.ver("/administrador/usuarios/")
ok("El panel pide la clave privada", adm.url.startswith("/administrador/acceso/?next="), adm.url)
adm.enviar("/administrador/acceso/", dict(clave=CLAVE_ADMIN, next=P + "/administrador/verificaciones/"))
ok("Con la clave entra y sigue a donde iba", adm.url == "/administrador/verificaciones/", adm.url)
ok("Ve las dos solicitudes pendientes", "Tienda de Prueba" in adm.html and "Raúl Repartidor" in adm.html)
doc = re.search(re.escape(P) + r"(/usuario/documentos/[0-9a-f-]+/)", adm.html).group(1)
adm.ver(doc)
ok("El administrador abre el documento", adm.codigo == 200 and adm.crudo == FOTO, adm.tipo)
cli.ver(doc)
ok("Otra persona no puede abrir el documento", cli.crudo != FOTO)
idv, idr, idc = (sql(f"SELECT Id_usuario FROM wp_mx_usuario WHERE Correo='{m}'") for m in (v_mail, r_mail, c_mail))
adm.enviar(f"/administrador/vendedor/{idv}/verificar/", dict(verificado="si"), desde="/administrador/verificaciones/")
adm.enviar(f"/administrador/repartidor/{idr}/verificar/", dict(verificado="si"), desde="/administrador/verificaciones/")
ok("Aprueba la tienda y el repartidor", sql(f"SELECT GROUP_CONCAT(Estado) FROM wp_mx_usuario WHERE Id_usuario IN ({idv},{idr})") == "Activo,Activo")
ven.enviar("/login/", dict(correo=v_mail, contrasena=v_clave), desde="/login/")
ok("La tienda aprobada entra a su panel", ven.url == "/vendedor/" and ven.codigo == 200, ven.url)
rep.enviar("/login/", dict(correo=r_mail, contrasena=r_clave), desde="/login/")
ok("El repartidor aprobado entra a su panel", rep.url == "/repartidor/" and rep.codigo == 200, rep.url)
ven.ver("/administrador/acceso/")
ok("CP-13 Un vendedor no entra a administración aunque conozca la clave", "exclusiva para administradores" in ven.avisos() and not ven.url.startswith("/administrador"), ven.url)
ven.ver("/repartidor/")
ok("Cada rol solo usa su panel", "No tienes permiso" in ven.avisos(), ven.avisos())

# ---------------------------------------------------------------- Productos
print("Productos")
pr = dict(Nom="Balón  de prueba", Prec="40000", Stock="5", Desc_text="Balón <script>alert(1)</script>", categoria="Deportes")
ven.enviar("/producto/nuevo/", dict(pr, Prec="50"), {}, desde="/producto/nuevo/")
ok("Precio mínimo de $100", "El precio mínimo es $100." in ven.html)
ven.enviar("/producto/nuevo/", pr, {"Foto_url": ("foto.jpg", FOTO)}, desde="/producto/nuevo/")
ok("Publica un producto con foto", "Producto publicado exitosamente." in ven.avisos() and "Balón de prueba" in ven.html, ven.avisos())
idp = sql(f"SELECT Id_prod FROM wp_mx_producto WHERE Id_ven={idv}")
cli.ver("/?q=" + urllib.parse.quote("balón de pru"))
ok("Aparece en el catálogo", "Balón de prueba" in cli.html)
cli.ver(f"/cliente/producto/{idp}/")
ok("El texto malicioso se muestra como texto, no se ejecuta", b"<script>alert(1)" not in cli.crudo and "Balón <script>" in cli.html)
sql(f"UPDATE wp_mx_vendedor SET verificado=0 WHERE Id_ven={idv}")
x.ver("/?q=" + urllib.parse.quote("balón de pru"))
ok("CP-07 Productos de tiendas no verificadas no aparecen", "Balón de prueba" not in x.html)
sql(f"UPDATE wp_mx_vendedor SET verificado=1 WHERE Id_ven={idv}")
x.ver("/")
x.enviar(f"/cliente/favorito/{idp}/", dict(next=P + "/"))
x.ver("/?favoritos=1")
ok("Favoritos sin iniciar sesión", "Balón de prueba" in x.html)

# ---------------------------------------------------------------- Compra
print("Compra")


def comprar(cantidad, metodo="Efectivo"):
    for _ in range(cantidad):
        cli.enviar(f"/cliente/carrito/agregar/{idp}/", desde=f"/cliente/producto/{idp}/")
    cli.enviar("/cliente/checkout/confirmar/", dict(metodo_pago=metodo), desde="/cliente/checkout/")
    m = re.match(r"/cliente/pedido/(\d+)/confirmado/", cli.url)
    return m.group(1) if m else None


cli.enviar(f"/cliente/carrito/agregar/{idp}/", desde=f"/cliente/producto/{idp}/")
cli.ver("/cliente/carrito/")
ok("CP-04 Totales: 40.000 + IVA 7.600 + envío 6.000 = 53.600", all(t in cli.html for t in ("$40.000", "$7.600", "$6.000", "$53.600")))
for _ in range(2):
    cli.enviar(f"/cliente/carrito/cantidad/{idp}/sumar/", desde="/cliente/carrito/")
ok("CP-04 Envío gratis desde $100.000: 120.000 + 22.800 = 142.800", "$142.800" in cli.html)
for _ in range(3):
    cli.enviar(f"/cliente/carrito/cantidad/{idp}/sumar/", desde="/cliente/carrito/")
ok("No deja agregar más del stock", "No hay más unidades disponibles." in cli.avisos() and "$200.000" in cli.html, cli.avisos())
cli.enviar("/cliente/checkout/confirmar/", dict(metodo_pago="Bitcoin"), desde="/cliente/checkout/")
ok("Medio de pago no válido", "Selecciona un medio de pago válido." in cli.avisos())
cli.enviar(f"/cliente/carrito/eliminar/{idp}/", desde="/cliente/carrito/")
ok("Quita el producto del carrito", "Producto eliminado del carrito." in cli.avisos())

p1 = comprar(2)
ok("CP-05 La compra crea el pedido", p1 is not None, cli.url + cli.avisos())
ok("CP-05 Descuenta el stock", sql(f"SELECT Stock FROM wp_mx_producto WHERE Id_prod={idp}") == "3")
ven.ver("/vendedor/pedidos/")
ok("CP-05 Le avisa a la tienda", f"Nuevo pedido #{p1}" in ven.html)
cli.enviar(f"/cliente/pedido/{p1}/cancelar/", desde=f"/cliente/pedido/{p1}/seguimiento/")
ok("CP-06 Cancelar devuelve el stock y anula el pago", sql(f"SELECT CONCAT(p.Stock,'/',g.Estado,'/',o.Estado) FROM wp_mx_producto p, wp_mx_pedido o JOIN wp_mx_pago g ON g.Id_Pago=o.Id_pago WHERE p.Id_prod={idp} AND o.Id_pedido={p1}") == "5/Anulado/Cancelado")
for _ in range(5):
    cli.enviar(f"/cliente/carrito/agregar/{idp}/", desde=f"/cliente/producto/{idp}/")
sql(f"UPDATE wp_mx_producto SET Stock=1 WHERE Id_prod={idp}")
cli.enviar("/cliente/checkout/confirmar/", dict(metodo_pago="Nequi"), desde="/cliente/checkout/")
ok("Vuelve a revisar el stock al pagar", "No hay suficientes unidades de Balón de prueba." in cli.avisos(), cli.avisos())
sql(f"UPDATE wp_mx_producto SET Stock=5 WHERE Id_prod={idp}")
cli.enviar(f"/cliente/carrito/eliminar/{idp}/", desde="/cliente/carrito/")

# ---------------------------------------------------------------- Entrega
print("Preparación y entrega")
p2 = comprar(2, "Nequi")
ven.ver(f"/vendedor/pedido/{p2}/etiqueta/")
ok("No hay etiqueta sin confirmar el pedido", "Confirma el pedido antes" in ven.avisos())
for estado, texto in (("Confirmado", "Pedido confirmado."), ("Preparando", "en preparación"), ("Listo", "listo para despacho")):
    ven.enviar(f"/vendedor/pedido/{p2}/listo/", dict(estado=estado), desde="/vendedor/pedidos/")
    ok(f"La tienda pasa el pedido a {estado}", texto in ven.avisos(), ven.avisos())
ven.enviar(f"/vendedor/pedido/{p2}/listo/", dict(estado="Confirmado"), desde="/vendedor/pedidos/")
ok("No permite devolver el estado", "no puede avanzar" in ven.avisos())
cli.enviar(f"/cliente/pedido/{p2}/cancelar/", desde=f"/cliente/pedido/{p2}/seguimiento/")
ok("El cliente ya no puede cancelar", "ya está en preparación" in cli.avisos())
ven.ver(f"/vendedor/pedido/{p2}/etiqueta/")
paquete, entrega, ide = sql(f"SELECT e.Codigo_paquete,o.Codigo_entrega,e.Id_Envio FROM wp_mx_envio e JOIN wp_mx_pedido o ON o.Id_pedido=e.Id_Pedido WHERE o.Id_pedido={p2}").split("\t")
ok("Etiqueta con código QR", 'class="segno"' in ven.html and paquete in ven.html)
rep.enviar(f"/repartidor/envio/{ide}/aceptar/", desde="/repartidor/")
ok("El repartidor debe estar disponible", "Debes estar disponible" in rep.avisos())
rep.enviar("/repartidor/disponibilidad/", dict(disponible="si"), desde="/repartidor/")
ok("Activa su disponibilidad y ve la ruta", "disponible" in rep.avisos() and "Tienda de Prueba" in rep.html)
# Segundo repartidor que intenta aceptar la misma ruta al mismo tiempo.
rep2 = Persona()
r2_mail, r2_clave = cuenta("repartidor2")
rep2.enviar("/register/", dict(dr, correo=r2_mail, contrasena=r2_clave, telefono="3004445566", nombre="Rosa Rutas", tipo_vehiculo="bicicleta"), {"documento_imagen": ("cc.jpg", FOTO)}, desde="/register/?role=repartidor")
idr2 = sql(f"SELECT Id_usuario FROM wp_mx_usuario WHERE Correo='{r2_mail}'")
adm.enviar(f"/administrador/repartidor/{idr2}/verificar/", dict(verificado="si"), desde="/administrador/verificaciones/")
rep2.enviar("/login/", dict(correo=r2_mail, contrasena=r2_clave), desde="/login/")
rep2.enviar("/repartidor/disponibilidad/", dict(disponible="si"), desde="/repartidor/")
hilos = [threading.Thread(target=q.enviar, args=(f"/repartidor/envio/{ide}/aceptar/",)) for q in (rep, rep2)]
[h.start() for h in hilos]
[h.join() for h in hilos]
gana = [("Aceptaste la ruta" in q.avisos()) for q in (rep, rep2)]
ok("CP-08 Dos repartidores a la vez: solo uno se queda con la ruta", sorted(gana) == [False, True], str([rep.avisos(), rep2.avisos()]))
R, idR = (rep, idr) if gana[0] else (rep2, idr2)
otro_rep = rep2 if R is rep else rep
accion = lambda q, **d: q.enviar(f"/repartidor/envio/{ide}/estado/", d, desde="/repartidor/")
accion(R, accion="recogido", codigo_paquete="MALO00")
ok("CP-09 Código de paquete incorrecto no deja recoger", "no coincide con la etiqueta" in R.avisos(), R.avisos())
accion(otro_rep, accion="recogido", codigo_paquete=paquete)
ok("Otro repartidor no puede tocar el envío", "no corresponde" in otro_rep.avisos(), otro_rep.avisos())
accion(R, accion="recogido", codigo_paquete=f"MX|{p2}|{paquete}")
ok("Recoge con el código del QR", "Paquete verificado." in R.avisos(), R.avisos())
accion(R, accion="novedad", motivo="Cliente ausente", detalle="Timbré dos veces")
ok("Reporta una novedad", "Novedad reportada." in R.avisos())
accion(R, accion="reintentar")
ok("Reintenta la entrega", "Reintento de entrega" in R.avisos())
accion(R, accion="entregado", codigo_entrega="000000" if entrega != "000000" else "111111")
ok("Código de entrega incorrecto no deja entregar", "El código de entrega no es correcto." in R.avisos())
R.enviar(f"/repartidor/envio/{ide}/estado/", dict(accion="entregado", codigo_entrega=entrega), {"foto_entrega": ("entrega.jpg", FOTO)}, desde="/repartidor/")
saldos = lambda: sql(f"SELECT CONCAT(v.saldo,'/',r.Gana_Totales) FROM wp_mx_vendedor v, wp_mx_repartidor r WHERE v.Id_ven={idv} AND r.Id_repar={idR}")
ok("CP-10 Entrega con código correcto y suma los saldos", "Entrega completada." in R.avisos() and saldos() == "80000/6000", R.avisos() + saldos())
accion(R, accion="entregado", codigo_entrega=entrega)
ok("CP-10 Los saldos se suman una sola vez", saldos() == "80000/6000", saldos())

# ---------------------------------------------------------------- Después de la entrega
print("Opiniones, reclamos y finanzas")
cli.ver(f"/cliente/pedido/{p2}/seguimiento/")
ok("Línea de tiempo del pedido", "Recibido por ti" in cli.html and cli.codigo == 200)
cli.enviar(f"/cliente/pedido/{p2}/recibido/")
ok("El cliente confirma que recibió y pasa a calificar", cli.url == f"/calificacion/pedido/{p2}/nueva/", cli.url)
cli.enviar(f"/calificacion/pedido/{p2}/nueva/", dict(Puntuacion="5", Comentario="Muy amable"))
ok("Califica al repartidor", "Gracias por calificar" in cli.avisos(), cli.avisos())
cli.ver(f"/calificacion/pedido/{p2}/nueva/")
ok("Una sola calificación por pedido", "Ya calificaste este pedido." in cli.avisos())
opinar = lambda q, **d: q.enviar(f"/cliente/producto/{idp}/opinar/", d, desde=f"/cliente/producto/{idp}/")
opinar(adm, Puntuacion="1", Comentario="No lo compré")
ok("Solo opina quien compró", "Puedes opinar sobre productos de tus pedidos." in adm.avisos(), adm.avisos())
opinar(cli, Puntuacion="4", Comentario="Muy bueno")
opinar(cli, Puntuacion="1", Comentario="Otro comentario")
ok("CP-11 Conserva las primeras estrellas y acepta más comentarios", sql(f"SELECT CONCAT((SELECT GROUP_CONCAT(Puntuacion) FROM wp_mx_puntuacion_producto WHERE Id_prod={idp}),'/',(SELECT COUNT(*) FROM wp_mx_opinion_producto WHERE Id_prod={idp}))") == "4/2")
cli.ver(f"/cliente/producto/{idp}/")
ok("El producto muestra el promedio", "4,0" in cli.html and "Otro comentario" in cli.html)
ven.enviar("/vendedor/finanzas/", dict(monto="50000"), desde="/vendedor/finanzas/")
ok("Sin cuenta bancaria no hay retiro", "Vincula una cuenta bancaria" in ven.html)
ven.enviar("/vendedor/negocio/editar/", dict(nombre_negocio="Tienda de Prueba", direccion="Calle 10 12-34, Popayán", telefono="3002223344", banco="Nequi", cuenta_bancaria="3002223344"), {}, desde="/vendedor/negocio/editar/")
ven.enviar("/vendedor/finanzas/", dict(monto="90000"), desde="/vendedor/finanzas/")
ok("CP-14 Retiro mayor al saldo se rechaza", "El monto supera tu saldo disponible." in ven.html)
ven.enviar("/vendedor/finanzas/", dict(monto="30000"), desde="/vendedor/finanzas/")
ok("Solicita un retiro", "Retiro en proceso." in ven.avisos() and saldos().startswith("50000/"), ven.avisos() + saldos())
ret = sql(f"SELECT MAX(id) FROM wp_mx_retiro_dinero WHERE vendedor={idv}")
adm.enviar(f"/administrador/retiro/{ret}/resolver/", dict(estado="Rechazado"), desde="/administrador/retiros/")
adm.enviar(f"/administrador/retiro/{ret}/resolver/", dict(estado="Rechazado"), desde="/administrador/retiros/")
ok("Retiro rechazado devuelve el saldo una sola vez", saldos().startswith("80000/"), saldos())

p3 = comprar(1, "Tarjeta")
adm.enviar(f"/administrador/pedido/{p3}/estado/", dict(estado="Cancelado"), desde=f"/detalle-pedido/{p3}/")
ok("El administrador cancela un pedido", sql(f"SELECT Estado FROM wp_mx_pedido WHERE Id_pedido={p3}") == "Cancelado")
sql(f"UPDATE wp_mx_pedido SET Fecha_confirmacion_cliente=NULL WHERE Id_pedido={p2}")
cli.enviar(f"/cliente/pedido/{p2}/reclamo/", dict(Motivo="Defectuoso", Descripcion="Llegó pinchado"), desde=f"/cliente/pedido/{p2}/seguimiento/")
ok("Abre un reclamo", "Recibimos tu reclamo." in cli.avisos(), cli.avisos())
rec = sql(f"SELECT Id_reclamo FROM wp_mx_reclamo WHERE Id_pedido={p2}")
adm.ver("/administrador/disputas/")
ok("El administrador ve la disputa", "Llegó pinchado" in adm.html and "Producto defectuoso" in adm.html)
adm.enviar(f"/administrador/reclamo/{rec}/resolver/", dict(decision="rechazar"))
ok("Para rechazar debe explicar por qué", "Explica al cliente" in adm.avisos())
adm.enviar(f"/administrador/reclamo/{rec}/resolver/", dict(decision="reembolsar", respuesta="Aprobado"))
ok("Reembolso: descuenta la venta de la tienda", saldos().startswith("0/") and sql(f"SELECT g.Estado FROM wp_mx_pago g JOIN wp_mx_pedido o ON o.Id_pago=g.Id_Pago WHERE o.Id_pedido={p2}") == "Reembolsado", saldos())

# ---------------------------------------------------------------- Moderación, usuarios y reportes
print("Moderación, usuarios y reportes")
cli.enviar(f"/cliente/producto/{idp}/reportar/", dict(Motivo="Falso", Detalle="No es original"), desde=f"/cliente/producto/{idp}/")
ok("Reporta una publicación", "Revisaremos esta publicación" in cli.avisos(), cli.avisos())
cli.enviar(f"/cliente/producto/{idp}/reportar/", dict(Motivo="Falso"), desde=f"/cliente/producto/{idp}/")
ok("Un solo reporte por cliente", "Ya habías reportado" in cli.avisos())
adm.enviar(f"/administrador/producto/{idp}/moderar/", dict(accion="pausar", causa="Falso"), desde="/administrador/moderacion/")
cli.ver(f"/cliente/producto/{idp}/")
ok("Pausar lo retira del catálogo", cli.codigo == 404)
ven.enviar(f"/producto/{idp}/publicacion/", desde="/producto/")
ok("La tienda no puede reactivarlo", "pausada por moderación" in ven.avisos())
adm.enviar(f"/administrador/producto/{idp}/moderar/", dict(accion="restaurar"), desde="/administrador/moderacion/")
ven.enviar(f"/producto/{idp}/eliminar/", desde="/producto/")
ok("Un producto con ventas se archiva, no se borra", "fue archivado" in ven.avisos(), ven.avisos())
adm.enviar("/administrador/banner/", dict(texto="Oferta de prueba", activo="si"), desde="/administrador/banner/")
x.ver("/")
ok("Cambia el banner de la tienda", "Oferta de prueba" in x.html)
adm.ver("/administrador/reportes/exportar/")
hoja = zipfile.ZipFile(io.BytesIO(adm.crudo))
ok("CP-15 Exporta un Excel válido", hoja.testzip() is None and "Clara Cliente" in hoja.read("xl/worksheets/sheet1.xml").decode(), adm.tipo)
Path(__file__).with_name("ventas.xlsx").write_bytes(adm.crudo)
adm.enviar(f"/administrador/usuario/{idc}/estado/", dict(estado="Bloqueado", motivo="x"), desde="/administrador/usuarios/")
ok("Bloquear exige un motivo", "Escribe el motivo" in adm.avisos())
adm.enviar(f"/administrador/usuario/{idc}/estado/", dict(estado="Bloqueado", motivo="Fraude en pagos"), desde="/administrador/usuarios/")
cli.ver("/cliente/perfil/")
ok("Bloquear cierra sus sesiones abiertas", cli.url.startswith("/usuario/ingresar/"), cli.url)
cli.enviar("/login/", dict(correo=c_mail, contrasena=c_clave), desde="/login/")
ok("CP-02 Cuenta bloqueada: «Esta cuenta no está activa.»", "Esta cuenta no está activa." in cli.avisos(), cli.avisos())
adm.enviar(f"/administrador/usuario/{idc}/estado/", dict(estado="Activo"), desde="/administrador/usuarios/")

# ---------------------------------------------------------------- Contraseña y seguridad
print("Contraseña y seguridad")
log = Path(r"C:/xampp/htdocs/web/wp/wordpress/wp-content/mx-privado/correos.log")
cli.enviar("/usuario/recuperar/", dict(correo=c_mail), desde="/usuario/recuperar/")
enlace = re.findall(r"visita este enlace: (\S+)", log.read_text(encoding="utf-8"))[-1].replace(B, "")
nueva = "Mx!" + secrets.token_urlsafe(9)
cli.enviar(enlace, dict(contrasena=nueva, confirmar=nueva + "x"), desde=enlace)
ok("Las dos contraseñas deben coincidir", "Las contraseñas no coinciden." in cli.html, cli.url)
cli.enviar(enlace, dict(contrasena=nueva, confirmar=nueva), desde=enlace)
cli.enviar("/login/", dict(correo=c_mail, contrasena=nueva), desde="/login/")
ok("CP-03 Recupera la contraseña con el enlace y entra", "¡Bienvenido, Clara Cliente!" in cli.avisos(), cli.avisos())
x.ver(enlace)
ok("CP-03 El enlace sirve una sola vez", "no es válido o ya venció" in x.avisos(), x.avisos())
r = Persona()
r._ir(urllib.request.Request(B + "/login/", b"correo=a&contrasena=b"))
ok("Formulario sin token de seguridad se rechaza", r.codigo == 403, str(r.codigo))
r.ver("/cliente/pedido/%s/cancelar/" % p2)
ok("Las acciones no se pueden hacer abriendo un enlace", r.codigo == 405, str(r.codigo))
otra = Persona()
otra.enviar("/login/", dict(correo=o_mail, contrasena=o_clave, next="//malo.example/"), desde="/login/")
ok("No redirige a páginas externas", otra.url == "/", otra.url)
otra.ver(f"/cliente/pedido/{p2}/seguimiento/")
ok("Un cliente no ve pedidos de otro", otra.codigo == 404, str(otra.codigo))
cli.ver("/wp-admin/")
ok("Un cliente no entra al escritorio de WordPress", "/wp-admin" not in cli.url, cli.url)

print("Todas las pantallas")
pantallas = {
    "cliente": (cli, ["/", "/catalogo/", "/cliente/", "/?filtro=recomendado", "/?filtro=mas_vendido", "/?filtro=envio_gratis", "/?categoria=Mascotas", "/cliente/carrito/", "/cliente/pedidos/", "/cliente/pedidos/?filtro=entregados", "/cliente/perfil/", "/cliente/perfil/editar/", "/notificaciones/", f"/cliente/pedido/{p2}/seguimiento/", f"/cliente/pedido/{p2}/confirmado/", "/cliente/producto/5/"]),
    "vendedor": (ven, ["/vendedor/", "/vendedor/pedidos/?estado=todos", "/vendedor/pedidos/?estado=Entregado", "/vendedor/finanzas/", "/vendedor/negocio/editar/", "/producto/", "/producto/?estado=pausados", "/producto/nuevo/", f"/producto/{idp}/editar/", "/notificaciones/"]),
    "repartidor": (R, ["/repartidor/", "/repartidor/perfil/editar/", "/notificaciones/"]),
    "administrador": (adm, ["/administrador/", "/administrador/usuarios/?tipo=Cliente&q=a", "/administrador/verificaciones/", "/administrador/moderacion/", "/administrador/disputas/?estado=todos", "/administrador/retiros/", "/administrador/reportes/", "/administrador/banner/", "/pedido/", "/pedido/?estado=Entregado", f"/detalle-pedido/{p2}/", "/envio/", "/envio/?estado=Entregado", "/pago/", "/calificacion/", "/notificaciones/"]),
}
for rol, (q, rutas) in pantallas.items():
    malas = []
    for ruta in rutas:
        q.ver(ruta)
        if q.codigo != 200 or q.url != ruta or "{%" in q.html or "{{" in q.html:
            malas.append(f"{ruta} {q.codigo} {q.url}")
        Path(__file__).with_name("salida").mkdir(exist_ok=True)
    ok(f"{len(rutas)} pantallas de {rol}", not malas, str(malas))

print("\nRESULTADO:", "TODO BIEN" if not fallos else f"{len(fallos)} fallas: {fallos}")
Path(__file__).with_name("marca.json").write_text(json.dumps(dict(marca=MARCA)))
