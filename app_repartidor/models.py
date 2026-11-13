from django.db import models

from pr_marketplace.model_fields import MySQLTinyIntField


class Repartidor(models.Model):
    Id_repar = models.OneToOneField(
        "app_usuario.Usuario",
        to_field="Id_usuario",
        on_delete=models.PROTECT,
        primary_key=True,
        db_column="Id_repar",
        related_name="repartidor",
    )
    Tipo_Vehi = models.CharField(max_length=50, db_column="Tipo_Vehi")
    Num_Lice = models.CharField(max_length=50, db_column="Num_Lice")
    Foto_Docu = models.CharField(max_length=255, db_column="Foto_Docu")
    Foto_Vehi = models.CharField(max_length=255, db_column="Foto_Vehi")
    Foto_Perfil = models.CharField(max_length=255, blank=True, default="")
    # EXTRA: documentos adicionales exigidos para motos y carros.
    Foto_Licencia = models.CharField(max_length=255, blank=True, default="", db_column="Foto_Licencia")
    Foto_Soat = models.CharField(max_length=255, blank=True, default="", db_column="Foto_Soat")
    Veri = MySQLTinyIntField(db_column="Veri")
    Gana_Totales = models.FloatField(db_column="Gana_Totales")
    # EXTRA: disponibilidad para recibir nuevas rutas.
    disponible = models.BooleanField(default=True)

    class Meta:
        db_table = "Repartidor"

    def __str__(self):
        return f"Repartidor {self.Id_repar_id}"
