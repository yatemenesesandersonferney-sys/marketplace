from decimal import Decimal, InvalidOperation

from django import template
from django.utils import formats
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()


# Trazos de 24x24 con línea de 1.75; se pintan con currentColor.
ICONOS = {
    "tienda": '<path d="M4 10v10h16V10"/><path d="M3 10 5 4h14l2 6"/><path d="M3 10a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0"/><path d="M10 20v-5h4v5"/>',
    "buscar": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    "carrito": '<circle cx="9" cy="20" r="1.4"/><circle cx="18" cy="20" r="1.4"/><path d="M2.5 3.5h2.2l2.4 11.2a1.5 1.5 0 0 0 1.5 1.2h8.8a1.5 1.5 0 0 0 1.5-1.1L21 8H6"/>',
    "campana": '<path d="M6 8a6 6 0 1 1 12 0c0 6.5 2.5 8 2.5 8h-17S6 14.5 6 8"/><path d="M10.3 20a1.9 1.9 0 0 0 3.4 0"/>',
    "usuario": '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    "usuarios": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14a6.5 6.5 0 0 1 3.5 6"/>',
    "escudo": '<path d="M12 3 4.5 6v5.5c0 4.6 3.2 8.2 7.5 9.5 4.3-1.3 7.5-4.9 7.5-9.5V6Z"/><path d="m9 12 2 2 4-4"/>',
    "inicio": '<path d="m3 10.5 9-7.5 9 7.5"/><path d="M5 9v11h14V9"/>',
    "salir": '<path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3"/><path d="M10 17l5-5-5-5"/><path d="M15 12H3"/>',
    "filtro": '<path d="M4 5h16l-6 7.5V19l-4 1.5v-8Z"/>',
    "estrella": '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9Z"/>',
    "mas": '<path d="M12 5v14M5 12h14"/>',
    "menos": '<path d="M5 12h14"/>',
    "papelera": '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
    "camion": '<path d="M2 6h11v10H2zM13 9h4.5l3.5 3.5V16h-8"/><circle cx="6.5" cy="17.5" r="2"/><circle cx="17" cy="17.5" r="2"/>',
    "paquete": '<path d="m12 3 8.5 4.5v9L12 21l-8.5-4.5v-9Z"/><path d="m3.5 7.5 8.5 4.5 8.5-4.5M12 12v9M8 5.2l8.5 4.6"/>',
    "mapa": '<path d="m9 4-6 2.5v13.5l6-2.5 6 2.5 6-2.5V4l-6 2.5Z"/><path d="M9 4v13.5M15 6.5V20"/>',
    "ubicacion": '<path d="M12 21s7-6.2 7-11.5a7 7 0 0 0-14 0C5 14.8 12 21 12 21Z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "navegar": '<path d="m3 11 18-8-8 18-2-8Z"/>',
    "check": '<path d="m4.5 12.5 5 5 10-11"/>',
    "check-circulo": '<circle cx="12" cy="12" r="9"/><path d="m8 12.5 2.8 2.8L16 9.8"/>',
    "x": '<path d="M6 6l12 12M18 6 6 18"/>',
    "alerta": '<path d="M12 3.5 2.5 20h19Z"/><path d="M12 10v4.5M12 17.5v.01"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.8v.01"/>',
    "flecha-izq": '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    "flecha-der": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "chevron-der": '<path d="m9 6 6 6-6 6"/>',
    "chevron-abajo": '<path d="m6 9 6 6 6-6"/>',
    "grafico": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "panel": '<rect x="3" y="3" width="7.5" height="9" rx="1.5"/><rect x="13.5" y="3" width="7.5" height="5" rx="1.5"/><rect x="13.5" y="11" width="7.5" height="10" rx="1.5"/><rect x="3" y="15" width="7.5" height="6" rx="1.5"/>',
    "caja": '<path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5Z"/><path d="m3 7.5 9 4.5 9-4.5M12 12v9"/>',
    "lista": '<path d="M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01"/>',
    "dinero": '<rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M6 9.5v.01M18 14.5v.01"/>',
    "billetera": '<path d="M4 7h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h11v3"/><path d="M16 13.5h.01"/>',
    "documento": '<path d="M14 3H6.5A1.5 1.5 0 0 0 5 4.5v15A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5V8Z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
    "bandera": '<path d="M5 21V4M5 4h11l-2 4 2 4H5"/>',
    "balanza": '<path d="M12 4v16M7 20h10M5 7h14M5 7l-2.5 6a3 3 0 0 0 5 0Zm14 0-2.5 6a3 3 0 0 0 5 0Z"/>',
    "descarga": '<path d="M12 4v11M7 10.5l5 5 5-5M4 19.5h16"/>',
    "imprimir": '<path d="M7 9V3.5h10V9M7 17H4.5V10a1 1 0 0 1 1-1h13a1 1 0 0 1 1 1v7H17"/><path d="M7 14h10v6.5H7z"/>',
    "qr": '<rect x="3.5" y="3.5" width="6" height="6" rx="1"/><rect x="14.5" y="3.5" width="6" height="6" rx="1"/><rect x="3.5" y="14.5" width="6" height="6" rx="1"/><path d="M14.5 14.5h2v2h-2zM18.5 18.5h2v2h-2zM18.5 14.5h2M14.5 18.5v2"/>',
    "camara": '<path d="M4 8h3l1.5-2.5h7L17 8h3a1 1 0 0 1 1 1v9.5a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1Z"/><circle cx="12" cy="13.2" r="3.5"/>',
    "editar": '<path d="M4 20h4L19 9a2.1 2.1 0 0 0-4-4L4 16Z"/><path d="m13.5 6.5 4 4"/>',
    "ojo": '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.8"/>',
    "pausa": '<path d="M9 5v14M15 5v14"/>',
    "reproducir": '<path d="m7 4.5 12 7.5-12 7.5Z"/>',
    "telefono": '<path d="M5 3.5h3.5L10 8l-2.3 1.4a11 11 0 0 0 6.9 6.9L16 14l4.5 1.5V19a1.5 1.5 0 0 1-1.6 1.5A16.5 16.5 0 0 1 3.5 5.1 1.5 1.5 0 0 1 5 3.5Z"/>',
    "reloj": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "tarjeta": '<rect x="2.5" y="5.5" width="19" height="13" rx="2"/><path d="M2.5 10h19M6 15h4"/>',
    "menu": '<path d="M4 6h16M4 12h16M4 18h16"/>',
    "ajustes": '<circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M4.6 4.6l2.1 2.1M17.3 17.3l2.1 2.1M2.5 12h3M18.5 12h3M4.6 19.4l2.1-2.1M17.3 6.7l2.1-2.1"/>',
    "etiqueta": '<path d="M3 12V4.5A1.5 1.5 0 0 1 4.5 3H12l9 9-9 9Z"/><path d="M7.5 7.5h.01"/>',
    "devolver": '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>',
    "candado": '<rect x="4.5" y="10.5" width="15" height="10" rx="2"/><path d="M8 10.5V7a4 4 0 0 1 8 0v3.5"/>',
    "vehiculo": '<circle cx="5.5" cy="17" r="3"/><circle cx="18.5" cy="17" r="3"/><path d="M5.5 17 9 9h5l4.5 8M14 9l-1.5-3H10M9 9l-1.5 3"/>',
}


@register.simple_tag
def icono(nombre, clase=""):
    trazos = ICONOS.get(nombre, ICONOS["info"])
    return format_html(
        '<svg class="ico {}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">{}</svg>',
        clase,
        mark_safe(trazos),
    )


@register.filter
def cop(valor):
    try:
        numero = Decimal(str(valor)).quantize(Decimal("1"))
    except (InvalidOperation, TypeError, ValueError):
        return "$0"
    formateado = f"{numero:,.0f}".replace(",", ".")
    return f"${formateado}"


TONOS_ESTADO = {
    # Pedido
    "Pendiente": "amarillo",
    "Confirmado": "azul",
    "Preparando": "azul",
    "Listo": "morado",
    "En_camino": "azul",
    "Entregado": "verde",
    "Cancelado": "gris",
    # Usuario
    "Activo": "verde",
    "Inactivo": "gris",
    "Bloqueado": "rojo",
    # Envío
    "Sin_asignar": "gris",
    "Repartidor_asignado": "azul",
    "Recogido": "azul",
    "Novedad": "rojo",
    # Retiros, reclamos y pagos
    "Aprobado": "verde",
    "Rechazado": "rojo",
    "Abierto": "amarillo",
    "Reembolsado": "morado",
    "Anulado": "gris",
    "Pausado": "rojo",
    "Descartado": "gris",
}


@register.filter
def tono(estado):
    return TONOS_ESTADO.get(str(estado), "gris")


@register.filter
def etiqueta_estado(estado):
    from app_pedido.servicios import ETIQUETAS_ESTADO

    return ETIQUETAS_ESTADO.get(str(estado), str(estado).replace("_", " "))


@register.simple_tag
def estrellas(valor, clase=""):
    """Cinco estrellas con relleno proporcional al promedio (admite decimales)."""
    try:
        puntaje = max(0.0, min(5.0, float(valor or 0)))
    except (TypeError, ValueError):
        puntaje = 0.0
    porcentaje = puntaje * 20
    trazo = ICONOS["estrella"]
    vacias = "".join(
        f'<svg class="ico" viewBox="0 0 24 24">{trazo}</svg>' for _ in range(5)
    )
    return format_html(
        '<span class="estrellas {}" role="img" aria-label="{} de 5 estrellas">'
        '<span class="estrellas-base">{}</span>'
        '<span class="estrellas-relleno" style="width:{}%">{}</span></span>',
        clase,
        f"{puntaje:.1f}".replace(".", ","),
        mark_safe(vacias),
        f"{porcentaje:.0f}",
        mark_safe(vacias),
    )


@register.filter
def iniciales(nombre):
    partes = [parte for parte in str(nombre).split() if parte]
    return "".join(parte[0] for parte in partes[:2]).upper() or "?"


ICONOS.update({
    "correo": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 6.5 8.5 6.5 8.5-6.5"/>',
    "corazon": '<path d="M12 20s-7.5-4.6-9.2-9.4A4.9 4.9 0 0 1 12 6.2a4.9 4.9 0 0 1 9.2 4.4C19.5 15.4 12 20 12 20Z"/>',
    "portapapeles": '<rect x="5" y="4.5" width="14" height="16.5" rx="2"/><path d="M9 4.5V3h6v1.5M9 10h6M9 14h6M9 18h3"/>',
    "tendencia": '<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "bicicleta": '<circle cx="5.5" cy="17" r="3.5"/><circle cx="18.5" cy="17" r="3.5"/><path d="M5.5 17 9 9.5h6.5l3 7.5M12 17l-3-7.5M14 6h2.5l-1 3.5"/>',
    "megafono": '<path d="M3 10v4a1 1 0 0 0 1 1h3l6 4V5L7 9H4a1 1 0 0 0-1 1Z"/><path d="M17 9a4 4 0 0 1 0 6"/>',
})

ICONO_POR_CAMPO = {
    "correo": "correo",
    "contrasena": "candado",
    "confirmar": "candado",
    "telefono": "telefono",
    "nombre": "usuario",
    "nombre_negocio": "tienda",
    "direccion": "ubicacion",
    "Dire": "ubicacion",
    "calle": "ubicacion",
    "numero": "ubicacion",
    "ciudad": "ubicacion",
    "nit_rut": "documento",
    "placa": "vehiculo",
    "monto": "dinero",
    "cuenta_bancaria": "tarjeta",
    "Nom": "caja",
    "Prec": "dinero",
    "Stock": "caja",
}


@register.filter
def icono_campo(nombre):
    return ICONO_POR_CAMPO.get(nombre, "")


@register.simple_tag
def grafico_lineas(serie, clave_valor="total", clave_fecha="fecha"):
    """Gráfico de líneas SVG (sin JavaScript) para series diarias de dinero."""
    valores = [float(punto.get(clave_valor) or 0) for punto in serie]
    fechas = [punto.get(clave_fecha) for punto in serie]
    if not valores:
        return ""
    ancho, alto = 700, 220
    izq, der, arriba, abajo = 52, 12, 12, 30
    util_x, util_y = ancho - izq - der, alto - arriba - abajo
    maximo = max(valores) or 1
    # Cuatro divisiones con valores redondos para las etiquetas del eje.
    bruto = maximo / 4
    magnitud = 10 ** max(len(str(int(bruto))) - 1, 0)
    division = next(m * magnitud for m in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10) if m * magnitud >= bruto)
    tope = division * 4 if max(valores) else 4000
    def x(i):
        return izq + (util_x * i / max(len(valores) - 1, 1))
    def y(v):
        return arriba + util_y - (v / tope) * util_y
    puntos = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(valores))
    area = f"{x(0):.1f},{arriba + util_y} {puntos} {x(len(valores) - 1):.1f},{arriba + util_y}"
    partes = [
        f'<svg class="grafico-lineas" viewBox="0 0 {ancho} {alto}" role="img" '
        f'aria-label="Ventas de los últimos {len(valores)} días">'
    ]
    for n in range(5):
        valor = tope * n / 4
        yy = y(valor)
        if tope >= 4000:
            miles = valor / 1000
            etiqueta = (
                f"${miles:,.0f}k".replace(",", ".")
                if miles == int(miles)
                else f"${miles:.1f}k".replace(".", ",")
            )
        else:
            etiqueta = f"${valor:,.0f}".replace(",", ".")
        partes.append(f'<line class="gl-guia" x1="{izq}" x2="{ancho - der}" y1="{yy:.1f}" y2="{yy:.1f}"/>')
        partes.append(f'<text class="gl-eje" x="{izq - 8}" y="{yy + 4:.1f}" text-anchor="end">{etiqueta}</text>')
    partes.append(f'<polygon class="gl-area" points="{area}"/>')
    partes.append(f'<polyline class="gl-linea" points="{puntos}"/>')
    for i, (v, fecha) in enumerate(zip(valores, fechas)):
        dia = formats.date_format(fecha, "D").lower() if fecha else ""
        valor_texto = f"${v:,.0f}".replace(",", ".")
        partes.append(
            f'<circle class="gl-punto{" gl-hoy" if i == len(valores) - 1 else ""}" cx="{x(i):.1f}" cy="{y(v):.1f}" r="4">'
            f"<title>{dia} {valor_texto}</title></circle>"
        )
        partes.append(f'<text class="gl-eje" x="{x(i):.1f}" y="{alto - 8}" text-anchor="middle">{dia}</text>')
    partes.append("</svg>")
    return mark_safe("".join(partes))
