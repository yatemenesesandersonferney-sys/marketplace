import io
import secrets
from datetime import datetime, timedelta

import xlsxwriter
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.views import redirect_to_login
from django.contrib.sessions.models import Session
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, F, Q, Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.timezone import localdate
from django.views.decorators.http import require_POST

from app_administrador.decorators import acceso_administrador_requerido
from app_administrador.models import Banner
from app_detalle_pedido.models import DetallePedido
from app_envio.models import Envio
from app_notificacion.servicios import notificar
from app_pago.models import Pago
from app_pedido.models import Pedido, Reclamo
from app_pedido.servicios import (
    ETIQUETAS_ESTADO,
    TRANSICIONES_ADMIN,
    cambiar_estado,
    enlace_seguimiento,
    reembolsar_pedido,
)
from app_producto.models import Producto, ReporteProducto
from app_repartidor.models import Repartidor
from app_vendedor.models import RetiroDinero, Vendedor

Usuario = get_user_model()

MAX_INTENTOS_ACCESO_ADMIN = 5
IVA = 0.19


def _volver(request, por_defecto):
    destino = request.POST.get("next", "")
    if destino and url_has_allowed_host_and_scheme(
        destino,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(destino)
    return redirect(por_defecto)


def acceso_administrador(request):
    if not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    if not request.user.puede_entrar_admin or request.user.Estado != "Activo":
        messages.error(request, "Esta sección es exclusiva para administradores.")
        return redirect("inicio_principal")
    if request.session.get("admin_access_granted"):
        return redirect("administrador:inicio")

    contexto = {"next": request.POST.get("next", request.GET.get("next", ""))}
    if request.method == "POST":
        intentos = request.session.get("admin_access_attempts", 0)
        if intentos >= MAX_INTENTOS_ACCESO_ADMIN:
            messages.error(
                request,
                "Se alcanzó el límite de 5 intentos. El acceso está bloqueado.",
            )
            return render(request, "app_administrador/acceso.html", contexto, status=429)

        clave = request.POST.get("clave", "")
        if secrets.compare_digest(clave, str(settings.ADMIN_ACCESS_CODE)):
            request.session["admin_access_granted"] = True
            request.session.pop("admin_access_attempts", None)
            destino = request.POST.get("next", "")
            if destino and url_has_allowed_host_and_scheme(
                destino,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(destino)
            return redirect("administrador:inicio")

        intentos += 1
        request.session["admin_access_attempts"] = intentos
        if intentos >= MAX_INTENTOS_ACCESO_ADMIN:
            messages.error(
                request,
                "Se alcanzó el límite de 5 intentos. El acceso está bloqueado.",
            )
            return render(request, "app_administrador/acceso.html", contexto, status=429)
        messages.error(request, "La clave de administrador no es correcta.")

    return render(request, "app_administrador/acceso.html", contexto)


@require_POST
def salir_administrador(request):
    request.session.pop("admin_access_granted", None)
    messages.success(request, "Cerraste el modo administrador.")
    return redirect("inicio_principal")


@acceso_administrador_requerido
def inicio_administrador(request):
    hoy = localdate()
    inicio = hoy - timedelta(days=6)
    pagos_validos = Pago.objects.filter(Estado=Pago.EstadoPago.APROBADO).exclude(
        pedido__Estado="Cancelado"
    )
    ventas_dia = {
        fila["Fec"]: fila["total"]
        for fila in pagos_validos.filter(Fec__gte=inicio)
        .values("Fec")
        .annotate(total=Sum("Val"))
    }
    ventas_7_dias = [
        {"fecha": inicio + timedelta(days=i), "total": ventas_dia.get(inicio + timedelta(days=i), 0)}
        for i in range(7)
    ]
    maximo = max((dia["total"] for dia in ventas_7_dias), default=0)
    for dia in ventas_7_dias:
        dia["porcentaje"] = int(dia["total"] * 100 / maximo) if maximo else 0

    ranking_vendedores = (
        DetallePedido.objects.filter(Id_pedido__Estado="Entregado")
        .values("Id_producto__Id_ven__Nom_Nego")
        .annotate(total=Sum("Subtotal"), pedidos=Count("Id_pedido", distinct=True))
        .order_by("-total")[:5]
    )
    ranking_repartidores = (
        Repartidor.objects.annotate(
            entregas=Count(
                "envios",
                filter=Q(envios__Estado_envio=Envio.EstadoEnvio.ENTREGADO),
                distinct=True,
            ),
            promedio=Avg("calificaciones__Puntuacion"),
        )
        .filter(entregas__gt=0)
        .select_related("Id_repar")
        .order_by("-entregas")[:5]
    )
    return render(
        request,
        "app_administrador/inicio.html",
        {
            "ventas_totales": pagos_validos.aggregate(total=Sum("Val"))["total"] or 0,
            "ventas_hoy": ventas_dia.get(hoy, 0),
            "pedidos_hoy": Pedido.objects.filter(Fecha=hoy).count(),
            "ticket_promedio": pagos_validos.aggregate(promedio=Avg("Val"))["promedio"] or 0,
            "usuarios_activos": Usuario.objects.filter(Estado="Activo").count(),
            "ventas_7_dias": ventas_7_dias,
            "pedidos": Pedido.objects.select_related("Id_clie__Id_clie", "Id_pago")
            .order_by("-Fecha", "-Id_pedido")[:8],
            "vendedores_pendientes": Vendedor.objects.filter(
                verificado=False, Id_ven__Estado="Pendiente"
            ).count(),
            "repartidores_pendientes": Repartidor.objects.filter(
                Veri=0, Id_repar__Estado="Pendiente"
            ).count(),
            "retiros_pendientes": RetiroDinero.objects.filter(
                estado=RetiroDinero.Estado.PENDIENTE
            ).count(),
            "retiros_pendientes_list": RetiroDinero.objects.filter(
                estado=RetiroDinero.Estado.PENDIENTE
            ).select_related("vendedor")[:5],
            "reportes_abiertos": ReporteProducto.objects.filter(
                Estado=ReporteProducto.EstadoReporte.ABIERTO
            ).count(),
            "reclamos_abiertos": Reclamo.objects.filter(Estado=Reclamo.EstadoReclamo.ABIERTO).count(),
            "novedades": Envio.objects.filter(Estado_envio=Envio.EstadoEnvio.NOVEDAD).count(),
            "ranking_vendedores": ranking_vendedores,
            "ranking_repartidores": ranking_repartidores,
            "etiquetas_estado": ETIQUETAS_ESTADO,
        },
    )


@acceso_administrador_requerido
def banner_administrador(request):
    banner = Banner.objects.first()
    if request.method == "POST":
        texto = " ".join(request.POST.get("texto", "").split())[:160]
        activo = request.POST.get("activo") == "si"
        if not texto:
            messages.error(request, "Escribe el mensaje del banner.")
        else:
            if banner is None:
                banner = Banner(Texto=texto, Activo=activo)
            else:
                banner.Texto, banner.Activo = texto, activo
            banner.save()
            messages.success(request, "Banner actualizado.")
            return redirect("administrador:banner")
    return render(request, "app_administrador/banner.html", {"banner": banner})


@acceso_administrador_requerido
def usuarios_administrador(request):
    usuarios = Usuario.objects.order_by("-Id_usuario")
    query = request.GET.get("q", "").strip()
    if query:
        usuarios = usuarios.filter(
            Q(Nombre__icontains=query) | Q(Correo__icontains=query) | Q(Telefono__icontains=query)
        )
    tipo = request.GET.get("tipo", "")
    if tipo in ("Cliente", "Vendedor", "Repartidor", "Administrador"):
        usuarios = usuarios.filter(TD=tipo)
    estado = request.GET.get("estado", "")
    if estado in ("Activo", "Inactivo", "Bloqueado", "Pendiente"):
        usuarios = usuarios.filter(Estado=estado)
    pagina = Paginator(usuarios, 25).get_page(request.GET.get("pagina"))
    return render(
        request,
        "app_administrador/usuarios.html",
        {"pagina": pagina, "query": query, "tipo": tipo, "estado": estado},
    )


def _cerrar_sesiones(usuario):
    """Invalida las sesiones activas del usuario (bloqueo por fraude)."""
    for sesion in Session.objects.filter(expire_date__gte=timezone.now()):
        if sesion.get_decoded().get("_auth_user_id") == str(usuario.pk):
            sesion.delete()


@acceso_administrador_requerido
@require_POST
def cambiar_estado_usuario(request, id):
    usuario = get_object_or_404(Usuario, pk=id)
    estado = request.POST.get("estado")
    motivo = request.POST.get("motivo", "").strip()
    estados_permitidos = {"Activo", "Inactivo", "Bloqueado", "Pendiente"}
    if estado not in estados_permitidos:
        messages.error(request, "El estado solicitado no es válido.")
    elif usuario.pk == request.user.pk and estado != "Activo":
        messages.error(request, "No puedes desactivar tu propia cuenta.")
    elif estado == "Bloqueado" and len(motivo) < 5:
        messages.error(request, "Escribe el motivo del bloqueo.")
    else:
        usuario.Estado = estado
        usuario.Motivo_bloqueo = motivo if estado == "Bloqueado" else ""
        usuario.save(update_fields=("Estado", "Motivo_bloqueo"))
        if estado in ("Bloqueado", "Inactivo"):
            _cerrar_sesiones(usuario)
        if estado == "Bloqueado":
            notificar(
                usuario,
                "Tu cuenta fue suspendida",
                f"Suspendimos tu cuenta de MarketExpress. Motivo: {motivo}. "
                "Si crees que es un error, responde a este correo.",
                correo=True,
            )
        elif estado == "Activo":
            notificar(usuario, "Tu cuenta está activa", "Ya puedes usar MarketExpress con normalidad.")
        messages.success(request, f"Estado actualizado para {usuario.Nombre}.")
    return _volver(request, "administrador:usuarios")


@acceso_administrador_requerido
def verificaciones_administrador(request):
    return render(
        request,
        "app_administrador/verificaciones.html",
        {
            "vendedores": Vendedor.objects.filter(
                verificado=False, Id_ven__Estado="Pendiente"
            ).select_related("Id_ven"),
            "repartidores": Repartidor.objects.filter(
                Veri=0, Id_repar__Estado="Pendiente"
            ).select_related("Id_repar"),
        },
    )


@acceso_administrador_requerido
@require_POST
def verificar_vendedor(request, id):
    vendedor = get_object_or_404(Vendedor.objects.select_related("Id_ven"), pk=id)
    aprobado = request.POST.get("verificado") == "si"
    vendedor.verificado = aprobado
    vendedor.save(update_fields=("verificado",))
    vendedor.Id_ven.Estado = "Activo" if aprobado else "Inactivo"
    vendedor.Id_ven.save(update_fields=("Estado",))
    if aprobado:
        notificar(
            vendedor.Id_ven,
            "Tu tienda fue verificada",
            f"¡Bienvenido! {vendedor.Nom_Nego} ya puede publicar productos.",
            reverse("producto:publicar"),
            correo=True,
        )
    else:
        motivo = request.POST.get("motivo", "").strip() or "Los documentos no son legibles."
        notificar(
            vendedor.Id_ven,
            "No pudimos verificar tu tienda",
            f"Revisamos tus documentos y no fue posible aprobarlos. Motivo: {motivo}",
            correo=True,
        )
    messages.success(request, "Verificación del vendedor actualizada.")
    return _volver(request, "administrador:verificaciones")


@acceso_administrador_requerido
@require_POST
def verificar_repartidor(request, id):
    repartidor = get_object_or_404(Repartidor.objects.select_related("Id_repar"), pk=id)
    aprobado = request.POST.get("verificado") == "si"
    repartidor.Veri = int(aprobado)
    repartidor.save(update_fields=("Veri",))
    repartidor.Id_repar.Estado = "Activo" if aprobado else "Inactivo"
    repartidor.Id_repar.save(update_fields=("Estado",))
    if aprobado:
        notificar(
            repartidor.Id_repar,
            "Ya puedes recibir rutas",
            "Aprobamos tus documentos. Activa tu disponibilidad para recibir pedidos.",
            reverse("repartidor:inicio"),
            correo=True,
        )
    else:
        motivo = request.POST.get("motivo", "").strip() or "Los documentos no son legibles."
        notificar(
            repartidor.Id_repar,
            "No pudimos aprobar tus documentos",
            f"Motivo: {motivo}",
            correo=True,
        )
    messages.success(request, "Verificación del repartidor actualizada.")
    return _volver(request, "administrador:verificaciones")


@acceso_administrador_requerido
def moderacion_administrador(request):
    reportes = (
        Producto.objects.filter(reportes__Estado=ReporteProducto.EstadoReporte.ABIERTO)
        .annotate(total_reportes=Count("reportes", filter=Q(reportes__Estado="Abierto")))
        .select_related("Id_ven")
        .prefetch_related("reportes")
        .order_by("-total_reportes")
    )
    return render(
        request,
        "app_administrador/moderacion.html",
        {
            "productos_reportados": reportes,
            "moderados": Producto.objects.filter(moderado=True).select_related("Id_ven"),
            "motivos": ReporteProducto.MotivoReporte.choices,
        },
    )


@acceso_administrador_requerido
@require_POST
def moderar_producto(request, id):
    producto = get_object_or_404(Producto.objects.select_related("Id_ven__Id_ven"), pk=id)
    accion = request.POST.get("accion")
    if accion == "pausar":
        causa = request.POST.get("causa", "").strip()
        if not causa:
            messages.error(request, "Selecciona la causa de la pausa.")
            return redirect("administrador:moderacion")
        producto.moderado = True
        producto.activo = False
        producto.motivo_moderacion = causa
        producto.save(update_fields=("moderado", "activo", "motivo_moderacion"))
        producto.reportes.filter(Estado="Abierto").update(Estado=ReporteProducto.EstadoReporte.PAUSADO)
        notificar(
            producto.Id_ven.Id_ven,
            "Publicación pausada",
            f"Pausamos «{producto.Nom}» por incumplir las políticas: {causa}.",
            reverse("producto:inicio"),
            correo=True,
        )
        messages.success(request, f"«{producto.Nom}» fue retirado del catálogo.")
    elif accion == "descartar":
        producto.reportes.filter(Estado="Abierto").update(Estado=ReporteProducto.EstadoReporte.DESCARTADO)
        messages.success(request, "Reportes descartados.")
    elif accion == "restaurar":
        producto.moderado = False
        producto.motivo_moderacion = ""
        producto.save(update_fields=("moderado", "motivo_moderacion"))
        notificar(
            producto.Id_ven.Id_ven,
            "Publicación habilitada",
            f"«{producto.Nom}» ya puede publicarse de nuevo.",
            reverse("producto:inicio"),
        )
        messages.success(request, "La publicación puede volver a activarse.")
    return redirect("administrador:moderacion")


@acceso_administrador_requerido
def disputas_administrador(request):
    estado = request.GET.get("estado", "Abierto")
    reclamos = Reclamo.objects.select_related(
        "Id_pedido__Id_clie__Id_clie",
        "Id_pedido__Id_pago",
        "Id_pedido__envio__Id_Repartidor__Id_repar",
    ).prefetch_related("Id_pedido__detalles__Id_producto")
    if estado in Reclamo.EstadoReclamo.values:
        reclamos = reclamos.filter(Estado=estado)
    return render(
        request,
        "app_administrador/disputas.html",
        {"reclamos": reclamos, "estado": estado, "estados": Reclamo.EstadoReclamo.choices},
    )


@acceso_administrador_requerido
@require_POST
def resolver_reclamo(request, id):
    reclamo = get_object_or_404(
        Reclamo.objects.select_related("Id_pedido__Id_clie__Id_clie"), pk=id
    )
    decision = request.POST.get("decision")
    respuesta = request.POST.get("respuesta", "").strip()
    if reclamo.Estado != Reclamo.EstadoReclamo.ABIERTO:
        messages.error(request, "Este reclamo ya fue resuelto.")
    elif decision not in ("reembolsar", "rechazar"):
        messages.error(request, "La decisión no es válida.")
    elif decision == "rechazar" and not respuesta:
        messages.error(request, "Explica al cliente por qué se rechaza el reclamo.")
    else:
        with transaction.atomic():
            if decision == "reembolsar":
                reembolsar_pedido(reclamo.Id_pedido)
                reclamo.Estado = Reclamo.EstadoReclamo.REEMBOLSADO
            else:
                reclamo.Estado = Reclamo.EstadoReclamo.RECHAZADO
            reclamo.Respuesta = respuesta
            reclamo.save(update_fields=("Estado", "Respuesta"))
        cliente = reclamo.Id_pedido.Id_clie.Id_clie
        if decision == "reembolsar":
            notificar(
                cliente,
                "Reembolso aprobado",
                f"Aprobamos el reembolso del pedido #{reclamo.Id_pedido_id}. "
                "El dinero se devolverá por el mismo medio de pago.",
                enlace_seguimiento(reclamo.Id_pedido),
                correo=True,
            )
        else:
            notificar(
                cliente,
                "Respuesta a tu reclamo",
                f"Revisamos el pedido #{reclamo.Id_pedido_id}: {respuesta}",
                enlace_seguimiento(reclamo.Id_pedido),
                correo=True,
            )
        messages.success(request, "El reclamo fue cerrado.")
    return redirect("administrador:disputas")


@acceso_administrador_requerido
def retiros_administrador(request):
    return render(
        request,
        "app_administrador/retiros.html",
        {
            "pendientes": RetiroDinero.objects.filter(
                estado=RetiroDinero.Estado.PENDIENTE
            ).select_related("vendedor"),
            "resueltos": RetiroDinero.objects.exclude(
                estado=RetiroDinero.Estado.PENDIENTE
            ).select_related("vendedor")[:30],
        },
    )


@acceso_administrador_requerido
@require_POST
def resolver_retiro(request, id):
    estado = request.POST.get("estado")
    estados_permitidos = {
        RetiroDinero.Estado.APROBADO,
        RetiroDinero.Estado.RECHAZADO,
    }
    if estado not in estados_permitidos:
        messages.error(request, "La resolución solicitada no es válida.")
        return _volver(request, "administrador:retiros")

    with transaction.atomic():
        retiro = get_object_or_404(
            RetiroDinero.objects.select_for_update().select_related("vendedor__Id_ven"),
            pk=id,
        )
        if retiro.estado != RetiroDinero.Estado.PENDIENTE:
            messages.error(request, "Este retiro ya fue resuelto.")
        else:
            retiro.estado = estado
            retiro.save(update_fields=("estado",))
            if estado == RetiroDinero.Estado.RECHAZADO:
                Vendedor.objects.filter(pk=retiro.vendedor_id).update(
                    saldo=F("saldo") + retiro.monto
                )
            notificar(
                retiro.vendedor.Id_ven,
                f"Retiro {estado.lower()}",
                f"Tu solicitud de retiro por ${retiro.monto:,.0f} fue {estado.lower()}.".replace(",", "."),
                reverse("vendedor:solicitar_retiro"),
            )
            messages.success(request, "La solicitud de retiro fue resuelta.")
    return _volver(request, "administrador:retiros")


@acceso_administrador_requerido
@require_POST
def actualizar_estado_pedido(request, id):
    pedido = get_object_or_404(Pedido, pk=id)
    nuevo_estado = request.POST.get("estado")
    if (pedido.Estado, nuevo_estado) not in TRANSICIONES_ADMIN:
        messages.error(request, "El cambio solicitado no es válido para el estado actual.")
    else:
        cambiar_estado(pedido, nuevo_estado, motivo="Cancelado por administración.")
        messages.success(request, f"Pedido #{pedido.pk} actualizado a {nuevo_estado}.")
    return _volver(request, "administrador:inicio")


def _rango_fechas(request):
    hoy = localdate()
    try:
        desde = datetime.strptime(request.GET.get("desde", ""), "%Y-%m-%d").date()
    except ValueError:
        desde = hoy.replace(day=1)
    try:
        hasta = datetime.strptime(request.GET.get("hasta", ""), "%Y-%m-%d").date()
    except ValueError:
        hasta = hoy
    if desde > hasta:
        desde, hasta = hasta, desde
    return desde, hasta


def _datos_reporte(desde, hasta):
    pedidos = (
        Pedido.objects.filter(Fecha__gte=desde, Fecha__lte=hasta)
        .exclude(Estado="Cancelado")
        .select_related("Id_clie__Id_clie", "Id_pago", "envio")
        .annotate(subtotal=Sum("detalles__Subtotal"))
        .order_by("Fecha", "Id_pedido")
    )
    filas = []
    for pedido in pedidos:
        subtotal = float(pedido.subtotal or 0)
        envio = float(pedido.envio.Costo_Envio) if hasattr(pedido, "envio") else 0
        filas.append(
            {
                "pedido": pedido.Id_pedido,
                "fecha": pedido.Fecha,
                "cliente": pedido.Id_clie.Id_clie.Nombre,
                "estado": ETIQUETAS_ESTADO.get(pedido.Estado, pedido.Estado),
                "metodo": pedido.Id_pago.Met,
                "pago": pedido.Id_pago.get_Estado_display(),
                "subtotal": subtotal,
                "iva": round(subtotal * IVA),
                "envio": envio,
                "total": float(pedido.Total),
            }
        )
    return filas


@acceso_administrador_requerido
def reportes_administrador(request):
    desde, hasta = _rango_fechas(request)
    filas = _datos_reporte(desde, hasta)
    resumen = {
        "pedidos": len(filas),
        "subtotal": sum(fila["subtotal"] for fila in filas),
        "iva": sum(fila["iva"] for fila in filas),
        "envio": sum(fila["envio"] for fila in filas),
        "total": sum(fila["total"] for fila in filas),
    }
    por_vendedor = (
        DetallePedido.objects.filter(
            Id_pedido__Fecha__gte=desde, Id_pedido__Fecha__lte=hasta
        )
        .exclude(Id_pedido__Estado="Cancelado")
        .values("Id_producto__Id_ven__Nom_Nego")
        .annotate(total=Sum("Subtotal"), unidades=Sum("Cantidad"))
        .order_by("-total")
    )
    return render(
        request,
        "app_administrador/reportes.html",
        {
            "desde": desde,
            "hasta": hasta,
            "filas": filas[:50],
            "resumen": resumen,
            "por_vendedor": por_vendedor,
        },
    )


@acceso_administrador_requerido
def exportar_reporte(request):
    desde, hasta = _rango_fechas(request)
    filas = _datos_reporte(desde, hasta)
    salida = io.BytesIO()
    libro = xlsxwriter.Workbook(salida, {"in_memory": True})
    titulo = libro.add_format({"bold": True, "font_size": 14})
    encabezado = libro.add_format(
        {"bold": True, "bg_color": "#2563EB", "font_color": "#FFFFFF", "border": 1}
    )
    dinero = libro.add_format({"num_format": "$#,##0", "border": 1})
    texto = libro.add_format({"border": 1})
    fecha = libro.add_format({"num_format": "yyyy-mm-dd", "border": 1})
    total_fmt = libro.add_format({"bold": True, "num_format": "$#,##0", "top": 2})

    hoja = libro.add_worksheet("Ventas")
    hoja.write(0, 0, f"MarketExpress · Ventas del {desde:%Y-%m-%d} al {hasta:%Y-%m-%d}", titulo)
    columnas = ("Pedido", "Fecha", "Cliente", "Estado", "Método", "Pago", "Subtotal", "IVA (19%)", "Envío", "Total")
    for col, nombre in enumerate(columnas):
        hoja.write(2, col, nombre, encabezado)
    for fila_idx, fila in enumerate(filas, start=3):
        hoja.write_number(fila_idx, 0, fila["pedido"], texto)
        hoja.write_datetime(fila_idx, 1, datetime.combine(fila["fecha"], datetime.min.time()), fecha)
        hoja.write(fila_idx, 2, fila["cliente"], texto)
        hoja.write(fila_idx, 3, fila["estado"], texto)
        hoja.write(fila_idx, 4, fila["metodo"], texto)
        hoja.write(fila_idx, 5, fila["pago"], texto)
        for col, clave in ((6, "subtotal"), (7, "iva"), (8, "envio"), (9, "total")):
            hoja.write_number(fila_idx, col, fila[clave], dinero)
    ultima = 3 + len(filas)
    hoja.write(ultima, 5, "Totales", libro.add_format({"bold": True, "top": 2}))
    for col in range(6, 10):
        letra = chr(ord("A") + col)
        hoja.write_formula(ultima, col, f"=SUM({letra}4:{letra}{ultima})", total_fmt)
    hoja.set_column(0, 0, 9)
    hoja.set_column(1, 1, 12)
    hoja.set_column(2, 2, 26)
    hoja.set_column(3, 5, 16)
    hoja.set_column(6, 9, 14)
    hoja.freeze_panes(3, 0)
    libro.close()

    respuesta = HttpResponse(
        salida.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    respuesta["Content-Disposition"] = (
        f'attachment; filename="ventas_{desde:%Y%m%d}_{hasta:%Y%m%d}.xlsx"'
    )
    return respuesta
