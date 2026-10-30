from django.db import models


class Cliente(models.Model):
    Id_clie = models.OneToOneField(
        "app_usuario.Usuario",
        to_field="Id_usuario",
        on_delete=models.PROTECT,
        primary_key=True,
        db_column="Id_clie",
        related_name="cliente",
    )
    Dire = models.CharField(max_length=200, db_column="Dire")
    Foto_perfil = models.ImageField(
        upload_to="perfiles/",
        max_length=255,
        blank=True,
        db_column="Foto_perfil",
    )

    class Meta:
        db_table = "Cliente"

    def __str__(self):
        return f"Cliente {self.Id_clie_id}"
