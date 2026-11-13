from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from app_usuario.models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    ordering = ("Correo",)
    list_display = ("Correo", "Nombre", "TD", "Estado", "Fecha_registro")
    list_filter = ("TD", "Estado", "is_superuser")
    search_fields = ("Correo", "Nombre")
    readonly_fields = ("Fecha_registro", "last_login")
    fieldsets = (
        (None, {"fields": ("Correo", "password")}),
        ("Datos personales", {"fields": ("Nombre", "Telefono", "Genero")}),
        ("Cuenta", {"fields": ("TD", "Estado", "Fecha_registro", "last_login")}),
        (
            "Permisos",
            {"fields": ("is_superuser", "groups", "user_permissions")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "Correo",
                    "Nombre",
                    "Telefono",
                    "TD",
                    "Estado",
                    "password1",
                    "password2",
                ),
            },
        ),
    )
