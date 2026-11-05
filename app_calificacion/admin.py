from django.contrib import admin

from app_calificacion.models import Calificacion, OpinionProducto, PuntuacionProducto


@admin.register(Calificacion)
class CalificacionAdmin(admin.ModelAdmin):
    list_display = ("Id_calificacion", "Puntuacion", "Fecha", "Id_pedido")


@admin.register(OpinionProducto)
class OpinionProductoAdmin(admin.ModelAdmin):
    list_display = ("Id_opinion", "Id_prod", "Id_clie", "Fecha")


@admin.register(PuntuacionProducto)
class PuntuacionProductoAdmin(admin.ModelAdmin):
    list_display = ("Id_puntuacion", "Id_prod", "Id_clie", "Puntuacion", "Fecha")
    list_filter = ("Puntuacion",)
