from django.db import models

from pr_marketplace.model_fields import MySQLFloatField


class Producto(models.Model):
    class Categoria(models.TextChoices):
        DEPORTES = "Deportes", "Deportes"
        SUPLEMENTOS = "Suplementos", "Suplementos"
        ACCESORIOS = "Accesorios", "Accesorios"
        ROPA = "Ropa", "Ropa"

    Id_prod = models.AutoField(primary_key=True, db_column="Id_prod")
    Nom = models.CharField(max_length=100, db_column="Nom")
    Prec = MySQLFloatField(db_column="Prec")
    Stock = models.IntegerField(db_column="Stock")
    Desc_text = models.TextField(db_column="Desc_text")
    Foto_url = models.ImageField(
        upload_to="productos/",
        max_length=255,
        blank=True,
        db_column="Foto_url",
    )
    Fec_regis = models.DateField(db_column="Fec_regis")
    Meto_pago_preferido = models.CharField(
        max_length=50,
        db_column="Meto_pago_preferido",
    )
    Id_ven = models.ForeignKey(
        "app_vendedor.Vendedor",
        on_delete=models.PROTECT,
        db_column="Id_ven",
        related_name="productos",
    )
    # EXTRA: campos de publicación y filtros del catálogo.
    activo = models.BooleanField(default=True)
    categoria = models.CharField(
        max_length=30,
        choices=Categoria.choices,
        default=Categoria.ACCESORIOS,
    )
    mas_vendido = models.BooleanField(default=False)
    envio_gratis = models.BooleanField(default=False)

    class Meta:
        db_table = "Producto"

    def __str__(self):
        return self.Nom
