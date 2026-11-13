from django.contrib import admin

from app_notificacion.models import Notificacion


@admin.register(Notificacion)
class NotificacionAdmin(admin.ModelAdmin):
    list_display = ("Titulo", "Id_usuario", "Fecha", "Leida")
    list_filter = ("Leida",)
    search_fields = ("Titulo", "Mensaje", "Id_usuario__Correo")
