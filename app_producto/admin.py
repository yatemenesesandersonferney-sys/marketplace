from django.contrib import admin

from app_producto.models import Producto


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("Nom", "categoria", "Prec", "Stock", "activo", "mas_vendido")
    list_filter = ("categoria", "activo", "mas_vendido", "envio_gratis")
    search_fields = ("Nom", "Desc_text")
