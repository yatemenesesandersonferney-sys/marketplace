from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import quote_plus

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.timezone import localdate
from django.views.decorators.http import require_POST

from app_calificacion.models import OpinionProducto, PuntuacionProducto
from app_cliente.forms import (
    OpinionProductoForm,
    PerfilClienteForm,
    ReclamoForm,
    RegistroClienteForm,
    ReporteProductoForm,
)
from app_cliente.models import Cliente
from app_detalle_pedido.models import DetallePedido
from app_envio.models import Envio
from app_pago.models import Pago
from app_notificacion.servicios import notificar, notificar_administradores
from app_pedido.models import Pedido, Reclamo
from app_pedido.servicios import (
    ETIQUETAS_ESTADO,
    cancelar_pedido,
    generar_codigo_entrega,
    generar_codigo_paquete,
    vendedores_del_pedido,
)
from app_producto.models import Producto, ReporteProducto
from app_usuario.models import Usuario
from app_usuario.decorators import rol_requerido


IVA = Decimal("0.19")
COSTO_ENVIO = Decimal("6000")
ENVIO_GRATIS_DESDE = Decimal("100000")
METODOS_PAGO = ("Efectivo", "Tarjeta", "Transferencia", "Nequi")


def productos_visibles():
    """Productos que un cliente puede ver: publicados, sin moderar y de tiendas activas."""
    return Producto.objects.filter(
        activo=True,
        moderado=False,
        Id_ven__verificado=True,
        Id_ven__Id_ven__Estado="Activo",
    )


def calcular_totales(items):
    subtotal = sum(
        (Decimal(str(item["subtotal"])) for item in items),
        Decimal("0"),
    )
    impuestos = (subtotal * IVA).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    envio_gratis = bool(items) and all(
        "producto" in item and item["producto"].envio_gratis
        for item in items
    )
    envio = (
        Decimal("0")
        if subtotal >= ENVIO_GRATIS_DESDE or envio_gratis
        else COSTO_ENVIO
    )
    return {
        "subtotal": subtotal,
        "impuestos": impuestos,
        "costo_envio": envio,
        "total": subtotal + impuestos + envio,
        "falta_envio_gratis": max(ENVIO_GRATIS_DESDE - subtotal, Decimal("0")),
        "avance_envio": min(int(subtotal * 100 / ENVIO_GRATIS_DESDE), 100),
    }


def _cart_items(request, lock=False):
    carrito = request.session.get("carrito", {})
    product_ids = []
    quantities = {}
    for raw_id, raw_quantity in carrito.items():
        try:
            product_id = int(raw_id)
            quantity = int(raw_quantity)
        except (TypeError, ValueError):
            continue
        if product_id > 0 and quantity > 0:
            product_ids.append(product_id)
            quantities[product_id] = quantity

    query = productos_visibles().filter(Id_prod__in=product_ids)
    if lock:
        query = query.select_for_update()
    products = {product.Id_prod: product for product in query}
    items = []
    for product_id, quantity in quantities.items():
        product = products.get(product_id)
        if product is None:
            continue
        items.append(
            {
                "producto": product,
                "cantidad": quantity,
                "subtotal": Decimal(str(product.Prec)) * quantity,
            }
        )
    return items


def registro_cliente(request):
    if request.user.is_authenticated:
        return redirect("cliente:inicio")
    form = RegistroClienteForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if Usuario.objects.filter(Correo__iexact=form.cleaned_data["correo"]).exists():
            form.add_error("correo", "Ya existe una cuenta con este correo.")
        else:
            usuario = Usuario(
                Correo=form.cleaned_data["correo"],
                Nombre=form.cleaned_data["nombre"],
                Telefono=form.cleaned_data["telefono"],
                TD="Cliente",
                Estado="Activo",
                Genero="",
            )
            try:
                validate_password(form.cleaned_data["contrasena"], user=usuario)
            except ValidationError as error:
                form.add_error("contrasena", error)
            else:
                try:
                    with transaction.atomic():
                        usuario.set_password(form.cleaned_data["contrasena"])
                        usuario.save()
                        Cliente.objects.create(
                            Id_clie=usuario,
                            Dire=form.cleaned_data["direccion"],
                        )
                except IntegrityError:
                    form.add_error(
                        "correo",
                        "Ya existe una cuenta con este correo.",
                    )
                else:
                    login(request, usuario)
                    messages.success(request, f"¡Bienvenido, {usuario.Nombre}!")
                    destino = request.POST.get("next", "")
                    if destino and url_has_allowed_host_and_scheme(
                        destino,
                        allowed_hosts={request.get_host()},
                        require_https=request.is_secure(),
                    ):
                        return redirect(destino)
                    return redirect("cliente:inicio")
    return render(
        request,
        "app_cliente/registro.html",
        {"form": form, "next": request.POST.get("next", request.GET.get("next", ""))},
    )


def catalogo_publico(request):
    productos = productos_visibles().filter(Stock__gt=0).select_related("Id_ven")
    query = request.GET.get("q", "").strip()
    categoria = request.GET.get("categoria", "").strip()
    filtro = request.GET.get("filtro", "").strip()
    if query:
        productos = productos.filter(Nom__icontains=query)
    if categoria in Producto.Categoria.values:
        productos = productos.filter(categoria=categoria)
    favoritos = [int(valor) for valor in request.session.get("favoritos", [])]
    solo_favoritos = request.GET.get("favoritos") == "1"
    if solo_favoritos:
        productos = productos.filter(Id_prod__in=favoritos)
    if filtro == "mas_vendido":
        productos = productos.filter(mas_vendido=True)
    elif filtro == "recomendado":
        productos = productos.order_by("-mas_vendido", "Nom")
    elif filtro == "envio_gratis":
        productos = productos.filter(envio_gratis=True)
    productos = productos.annotate(
        promedio=Avg("puntuaciones__Puntuacion"),
        total_opiniones=Count("opiniones", distinct=True),
    )
    if filtro != "recomendado":
        productos = productos.order_by("-mas_vendido", "-Id_prod")

    # Vitrina de la portada: solo cuando no hay búsqueda ni filtros activos.
    portada = not (query or categoria or filtro or solo_favoritos)
    vitrina = (
        productos_visibles().filter(Stock__gt=0).select_related("Id_ven")
        .annotate(promedio=Avg("puntuaciones__Puntuacion"))
        .order_by("-Id_prod")
    )
    return render(
        request,
        "app_cliente/inicio.html",
        {
            "productos": productos,
            "favoritos": favoritos,
            "solo_favoritos": solo_favoritos,
            "query": query,
            "categoria_actual": categoria,
            "filtro_actual": filtro,
            "categorias": Producto.Categoria.choices,
            "portada": portada,
            "mas_vendidos": vitrina.filter(mas_vendido=True)[:10] if portada else [],
            "envio_gratis": vitrina.filter(envio_gratis=True)[:10] if portada else [],
        },
    )


def inicio_cliente(request):
    return catalogo_publico(request)


def sugerencias_busqueda(request):
    """Autocompletado del buscador: devuelve hasta 8 productos que coinciden."""
    query = request.GET.get("q", "").strip()
    resultados = []
    if len(query) >= 2:
        for producto in (
            productos_visibles()
            .filter(Stock__gt=0)
            .filter(Q(Nom__icontains=query) | Q(categoria__icontains=query))
            .order_by("-mas_vendido", "Nom")[:8]
        ):
            resultados.append(
                {
                    "nombre": producto.Nom,
                    "categoria": producto.get_categoria_display(),
                    "precio": float(producto.Prec),
                    "url": reverse("cliente:detalle_producto", args=(producto.Id_prod,)),
                }
            )
    return JsonResponse({"resultados": resultados})


@require_POST
def alternar_favorito(request, id):
    producto = get_object_or_404(productos_visibles(), Id_prod=id)
    favoritos = [int(valor) for valor in request.session.get("favoritos", [])]
    if producto.Id_prod in favoritos:
        favoritos.remove(producto.Id_prod)
        agregado = False
    else:
        favoritos.append(producto.Id_prod)
        agregado = True
    request.session["favoritos"] = favoritos
    if request.headers.get("Accept") == "application/json":
        return JsonResponse({"favorito": agregado, "total": len(favoritos)})
    destino = request.POST.get("next", "")
    if destino and url_has_allowed_host_and_scheme(
        destino,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(destino)
    return redirect("inicio_principal")


def _cliente_compro(usuario, producto):
    if not usuario.is_authenticated or usuario.TD != "Cliente":
        return False
    return (
        DetallePedido.objects.filter(
            Id_producto=producto,
            Id_pedido__Id_clie_id=usuario.pk,
        )
        .exclude(Id_pedido__Estado="Cancelado")
        .exists()
    )


def detalle_producto(request, id):
    producto = get_object_or_404(
        productos_visibles().select_related("Id_ven"), Id_prod=id
    )
    opiniones = list(producto.opiniones.select_related("Id_clie__Id_clie"))
    puntuaciones = producto.puntuaciones.all()
    resumen = puntuaciones.aggregate(promedio=Avg("Puntuacion"), total=Count("Id_puntuacion"))
    distribucion = {
        fila["Puntuacion"]: fila["total"]
        for fila in puntuaciones.values("Puntuacion").annotate(total=Count("Id_puntuacion"))
    }
    estrellas_por_cliente = dict(puntuaciones.values_list("Id_clie_id", "Puntuacion"))
    for opinion in opiniones:
        opinion.estrellas = estrellas_por_cliente.get(opinion.Id_clie_id)
    barras = [
        {
            "estrellas": estrellas,
            "total": distribucion.get(estrellas, 0),
            "porcentaje": int(distribucion.get(estrellas, 0) * 100 / resumen["total"])
            if resumen["total"]
            else 0,
        }
        for estrellas in (5, 4, 3, 2, 1)
    ]
    mi_puntuacion = (
        estrellas_por_cliente.get(request.user.pk) if request.user.is_authenticated else None
    )
    relacionados = (
        productos_visibles()
        .filter(categoria=producto.categoria, Stock__gt=0)
        .exclude(pk=producto.pk)[:4]
    )
    return render(
        request,
        "app_cliente/detalle.html",
        {
            "producto": producto,
            "opiniones": opiniones,
            "promedio": resumen["promedio"],
            "total_puntuaciones": resumen["total"],
            "barras": barras,
            "form": OpinionProductoForm(ya_puntuo=mi_puntuacion is not None),
            "reporte_form": ReporteProductoForm(),
            "puede_opinar": _cliente_compro(request.user, producto),
            "mi_puntuacion": mi_puntuacion,
            "relacionados": relacionados,
            "en_carrito": int(
                request.session.get("carrito", {}).get(str(producto.Id_prod), 0)
            ),
        },
    )


@rol_requerido("Cliente")
def mis_pedidos(request):
    pedidos = (
        Pedido.objects.filter(Id_clie_id=request.user.pk)
        .select_related("Id_pago", "reclamo")
        .prefetch_related("detalles__Id_producto")
        .order_by("-Fecha", "-Id_pedido")
    )
    filtro = request.GET.get("filtro", "")
    if filtro == "activos":
        pedidos = pedidos.exclude(Estado__in=("Entregado", "Cancelado"))
    elif filtro == "entregados":
        pedidos = pedidos.filter(Estado="Entregado")
    elif filtro == "cancelados":
        pedidos = pedidos.filter(Estado="Cancelado")
    calificados = set(
        Pedido.objects.filter(
            Id_clie_id=request.user.pk, calificaciones__isnull=False
        ).values_list("Id_pedido", flat=True)
    )
    return render(
        request,
        "app_cliente/pedidos.html",
        {
            "pedidos": pedidos,
            "filtro": filtro,
            "calificados": calificados,
            "etiquetas_estado": ETIQUETAS_ESTADO,
        },
    )


@rol_requerido("Cliente")
def mi_perfil(request):
    cliente = get_object_or_404(Cliente, pk=request.user.pk)
    pedidos = Pedido.objects.filter(Id_clie=cliente)
    return render(
        request,
        "app_cliente/perfil.html",
        {
            "cliente": cliente,
            "usuario": request.user,
            "total_pedidos": pedidos.count(),
            "pedidos_activos": pedidos.exclude(Estado__in=("Entregado", "Cancelado")).count(),
            "total_opiniones": cliente.opiniones.count(),
        },
    )


@rol_requerido("Cliente")
def editar_perfil(request):
    cliente = get_object_or_404(Cliente, pk=request.user.pk)
    form = PerfilClienteForm(
        request.POST or None,
        request.FILES or None,
        instance=cliente,
        usuario=request.user,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Perfil actualizado.")
        return redirect("cliente:perfil")
    return render(
        request,
        "app_cliente/editar_perfil.html",
        {"form": form, "cliente": cliente},
    )


@rol_requerido("Cliente")
@require_POST
def agregar_carrito(request, id):
    producto = get_object_or_404(productos_visibles(), Id_prod=id)
    carrito = request.session.get("carrito", {})
    key = str(producto.Id_prod)
    current = int(carrito.get(key, 0))
    if producto.Stock <= current:
        messages.error(request, "No hay más unidades disponibles.")
    else:
        carrito[key] = current + 1
        request.session["carrito"] = carrito
        messages.success(request, f"{producto.Nom} se agregó al carrito.")
    destino = request.POST.get("next", "")
    if destino and url_has_allowed_host_and_scheme(
        destino,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(destino)
    return redirect("cliente:detalle_producto", id=id)


@rol_requerido("Cliente")
def ver_carrito(request):
    items = _cart_items(request)
    if len(items) != len(request.session.get("carrito", {})):
        request.session["carrito"] = {
            str(item["producto"].Id_prod): item["cantidad"] for item in items
        }
    return render(
        request,
        "app_cliente/carrito.html",
        {"items": items, **calcular_totales(items)},
    )


@rol_requerido("Cliente")
@require_POST
def cambiar_cantidad(request, id, accion):
    if accion not in ("sumar", "restar"):
        messages.error(request, "La acción solicitada no es válida.")
        return redirect("cliente:carrito")
    producto = get_object_or_404(productos_visibles(), Id_prod=id)
    carrito = request.session.get("carrito", {})
    key = str(producto.Id_prod)
    cantidad = int(carrito.get(key, 0))
    if accion == "sumar":
        if cantidad >= producto.Stock:
            messages.error(request, "No hay más unidades disponibles.")
        else:
            carrito[key] = cantidad + 1
    elif cantidad <= 1:
        carrito.pop(key, None)
    else:
        carrito[key] = cantidad - 1
    request.session["carrito"] = carrito
    return redirect("cliente:carrito")


@rol_requerido("Cliente")
@require_POST
def eliminar_carrito(request, id):
    carrito = request.session.get("carrito", {})
    carrito.pop(str(id), None)
    request.session["carrito"] = carrito
    messages.success(request, "Producto eliminado del carrito.")
    return redirect("cliente:carrito")


@rol_requerido("Cliente")
def checkout(request):
    items = _cart_items(request)
    if not items:
        messages.error(request, "Agrega productos antes de realizar el pedido.")
        return redirect("cliente:inicio")
    if not hasattr(request.user, "cliente"):
        messages.error(request, "La cuenta no tiene un perfil de cliente.")
        return redirect("cliente:inicio")
    return render(
        request,
        "app_cliente/checkout.html",
        {
            "items": items,
            "metodos_pago": METODOS_PAGO,
            "direccion": request.user.cliente.Dire,
            **calcular_totales(items),
        },
    )


@rol_requerido("Cliente")
@require_POST
def confirmar_pago(request):
    metodo = request.POST.get("metodo_pago", "")
    if metodo not in METODOS_PAGO:
        messages.error(request, "Selecciona un medio de pago válido.")
        return redirect("cliente:checkout")

    with transaction.atomic():
        items = _cart_items(request, lock=True)
        if not items:
            messages.error(request, "El carrito está vacío.")
            return redirect("cliente:inicio")

        for item in items:
            if item["cantidad"] > item["producto"].Stock:
                messages.error(
                    request,
                    f"No hay suficientes unidades de {item['producto'].Nom}.",
                )
                return redirect("cliente:carrito")

        cliente = get_object_or_404(Cliente, pk=request.user.pk)
        totales = calcular_totales(items)
        pago = Pago.objects.create(
            Met=metodo,
            Fec=localdate(),
            Val=float(totales["total"]),
        )
        pedido = Pedido.objects.create(
            Fecha=localdate(),
            Total=float(totales["total"]),
            Estado="Pendiente",
            Id_clie=cliente,
            Id_pago=pago,
            Codigo_entrega=generar_codigo_entrega(),
        )
        for item in items:
            producto = item["producto"]
            DetallePedido.objects.create(
                Id_pedido=pedido,
                Id_producto=producto,
                Cantidad=item["cantidad"],
                Precio_unitario=float(producto.Prec),
                Subtotal=float(item["subtotal"]),
            )
            producto.Stock -= item["cantidad"]
            producto.save(update_fields=("Stock",))

        Envio.objects.create(
            Distancia_km=0,
            Costo_Envio=float(totales["costo_envio"]),
            Direccion_Entrega=cliente.Dire,
            Id_Pedido=pedido,
            Codigo_paquete=generar_codigo_paquete(),
        )
        for vendedor in vendedores_del_pedido(pedido):
            notificar(
                vendedor.Id_ven,
                f"Nuevo pedido #{pedido.Id_pedido}",
                f"{request.user.Nombre} compró productos de tu tienda. "
                "Confírmalo para empezar a prepararlo.",
                reverse("vendedor:pedidos"),
            )

    request.session["carrito"] = {}
    messages.success(request, "Pedido confirmado.")
    return redirect("cliente:pedido_confirmado", id=pedido.Id_pedido)


@rol_requerido("Cliente")
def pedido_confirmado(request, id):
    pedido = get_object_or_404(
        Pedido.objects.select_related("envio", "Id_pago").prefetch_related(
            "detalles__Id_producto"
        ),
        Id_pedido=id,
        Id_clie_id=request.user.pk,
    )
    mapa_url = (
        "https://www.google.com/maps/search/?api=1&query="
        + quote_plus(pedido.envio.Direccion_Entrega)
    )
    return render(
        request,
        "app_cliente/pedido_confirmado.html",
        {"pedido": pedido, "mapa_url": mapa_url},
    )


@rol_requerido("Cliente")
def seguimiento_pedido(request, id):
    pedido = get_object_or_404(
        Pedido.objects.select_related(
            "envio", "envio__Id_Repartidor__Id_repar", "Id_pago"
        ).prefetch_related("detalles__Id_producto"),
        Id_pedido=id,
        Id_clie_id=request.user.pk,
    )
    mapa_url = (
        "https://www.google.com/maps/search/?api=1&query="
        + quote_plus(pedido.envio.Direccion_Entrega)
    )
    # "Preparando" comparte paso con "Confirmado" en la línea de tiempo.
    pasos = ("Pendiente", "Confirmado", "Listo", "En_camino", "Entregado")
    estado_paso = "Confirmado" if pedido.Estado == "Preparando" else pedido.Estado
    paso_actual = pasos.index(estado_paso) if estado_paso in pasos else -1
    linea_tiempo = [
        {
            "estado": estado,
            "etiqueta": ETIQUETAS_ESTADO[estado],
            "completado": paso_actual >= indice,
            "actual": paso_actual == indice,
        }
        for indice, estado in enumerate(pasos)
    ]
    recibido = pedido.Fecha_confirmacion_cliente is not None
    if recibido:
        linea_tiempo[-1]["actual"] = False
    linea_tiempo.append(
        {"estado": "Recibido", "etiqueta": "Recibido por ti", "completado": recibido, "actual": recibido}
    )
    reclamo = Reclamo.objects.filter(Id_pedido=pedido).first()
    return render(
        request,
        "app_cliente/seguimiento.html",
        {
            "pedido": pedido,
            "mapa_url": mapa_url,
            "linea_tiempo": linea_tiempo,
            "etiqueta_estado": ETIQUETAS_ESTADO.get(pedido.Estado, pedido.Estado),
            "repartidor": pedido.envio.Id_Repartidor,
            "reclamo": reclamo,
            # Quien dice no haber recibido el pedido llega al reclamo con ese motivo.
            "reclamo_form": ReclamoForm(
                initial={"Motivo": Reclamo.MotivoReclamo.NO_ENTREGADO}
                if pedido.espera_confirmacion_cliente
                else None
            ),
            "puede_reclamar": reclamo is None
            and pedido.Estado in ("Entregado", "En_camino"),
            "calificado": pedido.calificaciones.exists(),
        },
    )


@rol_requerido("Cliente")
@require_POST
def cancelar_pedido_cliente(request, id):
    pedido = get_object_or_404(Pedido, Id_pedido=id, Id_clie_id=request.user.pk)
    if not pedido.cancelable:
        messages.error(request, "Este pedido ya está en preparación y no se puede cancelar.")
    else:
        cancelar_pedido(pedido, "Cancelado por el cliente.")
        messages.success(request, f"Cancelaste el pedido #{pedido.Id_pedido}.")
    return redirect("cliente:seguimiento_pedido", id=id)


@rol_requerido("Cliente")
@require_POST
def confirmar_recibido(request, id):
    pedido = get_object_or_404(
        Pedido.objects.select_related("envio__Id_Repartidor__Id_repar"),
        Id_pedido=id,
        Id_clie_id=request.user.pk,
    )
    confirmado = (
        Pedido.objects.filter(
            pk=pedido.pk,
            Estado="Entregado",
            Fecha_confirmacion_cliente__isnull=True,
            reclamo__isnull=True,
        ).update(Fecha_confirmacion_cliente=timezone.now())
        if pedido.espera_confirmacion_cliente
        else 0
    )
    if not confirmado:
        messages.error(request, "Este pedido no está esperando tu confirmación.")
        return redirect("cliente:seguimiento_pedido", id=id)

    repartidor = pedido.envio.Id_Repartidor
    if repartidor is not None:
        notificar(
            repartidor.Id_repar,
            f"Pedido #{pedido.pk} recibido",
            f"{request.user.Nombre} confirmó que recibió el pedido #{pedido.pk}.",
            reverse("repartidor:inicio"),
        )
    messages.success(request, "Gracias por confirmar que recibiste tu pedido.")
    if repartidor is not None and not pedido.calificaciones.exists():
        return redirect("calificacion:crear", id=id)
    return redirect("cliente:seguimiento_pedido", id=id)


@rol_requerido("Cliente")
@require_POST
def abrir_reclamo(request, id):
    pedido = get_object_or_404(Pedido, Id_pedido=id, Id_clie_id=request.user.pk)
    if pedido.Estado not in ("Entregado", "En_camino") or Reclamo.objects.filter(
        Id_pedido=pedido
    ).exists():
        messages.error(request, "No puedes abrir un reclamo para este pedido.")
        return redirect("cliente:seguimiento_pedido", id=id)
    form = ReclamoForm(request.POST)
    if form.is_valid():
        reclamo = form.save(commit=False)
        reclamo.Id_pedido = pedido
        reclamo.save()
        notificar_administradores(
            f"Nuevo reclamo · pedido #{pedido.Id_pedido}",
            f"{request.user.Nombre}: {reclamo.get_Motivo_display()}.",
            reverse("administrador:disputas"),
        )
        messages.success(request, "Recibimos tu reclamo. Te responderemos pronto.")
    else:
        messages.error(request, "Describe el problema para poder revisarlo.")
    return redirect("cliente:seguimiento_pedido", id=id)


@rol_requerido("Cliente")
@require_POST
def reportar_producto(request, id):
    producto = get_object_or_404(productos_visibles(), Id_prod=id)
    form = ReporteProductoForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Selecciona el motivo del reporte.")
    else:
        _, creado = ReporteProducto.objects.get_or_create(
            Id_prod=producto,
            Id_clie_id=request.user.pk,
            defaults={
                "Motivo": form.cleaned_data["Motivo"],
                "Detalle": form.cleaned_data["Detalle"],
            },
        )
        if creado:
            notificar_administradores(
                "Publicación reportada",
                f"«{producto.Nom}» fue reportado por un cliente.",
                reverse("administrador:moderacion"),
            )
            messages.success(request, "Gracias. Revisaremos esta publicación.")
        else:
            messages.info(request, "Ya habías reportado esta publicación.")
    return redirect("cliente:detalle_producto", id=id)


@rol_requerido("Cliente")
@require_POST
def opinar_producto(request, id):
    producto = get_object_or_404(productos_visibles(), Id_prod=id)
    cliente = get_object_or_404(Cliente, pk=request.user.pk)
    if not _cliente_compro(request.user, producto):
        messages.error(request, "Puedes opinar sobre productos de tus pedidos.")
        return redirect("cliente:detalle_producto", id=id)

    # Las estrellas se dan una sola vez; los comentarios no tienen límite.
    ya_puntuo = PuntuacionProducto.objects.filter(Id_prod=producto, Id_clie=cliente).exists()
    form = OpinionProductoForm(request.POST, ya_puntuo=ya_puntuo)
    if form.is_valid():
        with transaction.atomic():
            if form.cleaned_data.get("Puntuacion"):
                PuntuacionProducto.objects.get_or_create(
                    Id_prod=producto,
                    Id_clie=cliente,
                    defaults={"Puntuacion": form.cleaned_data["Puntuacion"]},
                )
            if form.cleaned_data["Comentario"]:
                OpinionProducto.objects.create(
                    Id_prod=producto,
                    Id_clie=cliente,
                    Comentario=form.cleaned_data["Comentario"],
                )
        messages.success(request, "Gracias por tu opinión.")
    else:
        messages.error(request, form.errors.get("__all__", ["Revisa tu opinión."])[0])
    return redirect("cliente:detalle_producto", id=id)


calificar_producto = opinar_producto
