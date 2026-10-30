from django.contrib import admin

from app_cliente.models import Cliente


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("Id_clie", "Dire")
    search_fields = ("Dire", "Id_clie__Nombre", "Id_clie__Correo")
