from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import localdate
from django.views.decorators.http import require_POST

from app_producto.forms import ProductoForm
from app_producto.models import Producto
from app_usuario.decorators import rol_requerido
from app_vendedor.models import Vendedor


@rol_requerido("Vendedor")
def inicio_producto(request):
    vendedor = get_object_or_404(Vendedor, pk=request.user.pk)
    productos = vendedor.productos.order_by("-activo", "Nom")
    query = request.GET.get("q", "").strip()
    if query:
        productos = productos.filter(Nom__icontains=query)
    estado = request.GET.get("estado", "")
    if estado == "publicados":
        productos = productos.filter(activo=True, moderado=False)
    elif estado == "pausados":
        productos = productos.filter(activo=False)
    elif estado == "sin_stock":
        productos = productos.filter(Stock=0)
    return render(
        request,
        "app_producto/inicio.html",
        {
            "vendedor": vendedor,
            "productos": productos,
            "query": query,
            "estado": estado,
        },
    )


@rol_requerido("Vendedor")
def publicar_producto(request):
    vendedor = get_object_or_404(Vendedor, pk=request.user.pk)
    form = ProductoForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        producto = form.save(commit=False)
        producto.Id_ven = vendedor
        producto.Fec_regis = localdate()
        producto.Meto_pago_preferido = "Efectivo"
        producto.save()
        messages.success(request, "Producto publicado exitosamente.")
        return redirect("producto:inicio")
    return render(
        request,
        "app_producto/formulario.html",
        {"form": form, "titulo": "Agregar producto"},
    )


@rol_requerido("Vendedor")
def editar_producto(request, id):
    vendedor = get_object_or_404(Vendedor, pk=request.user.pk)
    producto = get_object_or_404(Producto, Id_prod=id, Id_ven=vendedor)
    form = ProductoForm(
        request.POST or None,
        request.FILES or None,
        instance=producto,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Producto actualizado.")
        return redirect("producto:inicio")
    return render(
        request,
        "app_producto/formulario.html",
        {"form": form, "titulo": "Editar producto", "producto": producto},
    )


@rol_requerido("Vendedor")
@require_POST
def cambiar_publicacion(request, id):
    vendedor = get_object_or_404(Vendedor, pk=request.user.pk)
    producto = get_object_or_404(Producto, Id_prod=id, Id_ven=vendedor)
    if producto.moderado:
        messages.error(
            request,
            "Esta publicación fue pausada por moderación y no se puede reactivar.",
        )
        return redirect("producto:inicio")
    producto.activo = not producto.activo
    producto.save(update_fields=("activo",))
    estado = "publicado" if producto.activo else "pausado"
    messages.success(request, f"El producto quedó {estado}.")
    return redirect("producto:inicio")


@rol_requerido("Vendedor")
@require_POST
def eliminar_producto(request, id):
    vendedor = get_object_or_404(Vendedor, pk=request.user.pk)
    producto = get_object_or_404(Producto, Id_prod=id, Id_ven=vendedor)
    if producto.detalles_pedido.exists():
        producto.activo = False
        producto.save(update_fields=("activo",))
        messages.success(
            request,
            "El producto fue archivado para conservar el historial de pedidos.",
        )
    else:
        producto.delete()
        messages.success(request, "El producto fue eliminado.")
    return redirect("producto:inicio")
