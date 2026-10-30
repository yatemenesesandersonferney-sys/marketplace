from django.db import models


class Administrador(models.Model):
    Id_admin = models.OneToOneField(
        "app_usuario.Usuario",
        to_field="Id_usuario",
        on_delete=models.PROTECT,
        primary_key=True,
        db_column="Id_admin",
        related_name="administrador",
    )
    Nivel_Acceso = models.CharField(max_length=50, db_column="Nivel_Acceso")

    class Meta:
        db_table = "Administrador"

    def __str__(self):
        return f"Administrador {self.Id_admin_id}"
