from django.db import models

from pr_marketplace.model_fields import MySQLFloatField


class Producto(models.Model):
    class Categoria(models.TextChoices):
        COMPUTADORES = "Computadores", "Computadores y portátiles"
        CELULARES = "Celulares", "Celulares y tablets"
        AUDIO = "Audio", "Audio y video"
        VIDEOJUEGOS = "Videojuegos", "Videojuegos"
        ELECTRODOMESTICOS = "Electrodomesticos", "Electrodomésticos"
        HOGAR = "Hogar", "Hogar y muebles"
        ROPA = "Ropa", "Ropa y calzado"
        ACCESORIOS = "Accesorios", "Accesorios"
        DEPORTES = "Deportes", "Deportes"
        SUPLEMENTOS = "Suplementos", "Suplementos"
        BELLEZA = "Belleza", "Belleza y cuidado personal"
        JUGUETES = "Juguetes", "Juguetes y bebés"
        LIBROS = "Libros", "Libros y papelería"
        MASCOTAS = "Mascotas", "Mascotas"
        HERRAMIENTAS = "Herramientas", "Herramientas y ferretería"
        MERCADO = "Mercado", "Mercado y bebidas"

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
    # EXTRA: moderación administrativa; el vendedor no puede republicarlo.
    moderado = models.BooleanField(default=False)
    motivo_moderacion = models.TextField(blank=True, default="")

    class Meta:
        db_table = "Producto"

    def __str__(self):
        return self.Nom

    @property
    def disponible(self):
        return self.activo and not self.moderado and self.Stock > 0


class ReporteProducto(models.Model):
    # EXTRA: denuncia de un cliente sobre una publicación.
    class MotivoReporte(models.TextChoices):
        PROHIBIDO = "Prohibido", "Contenido prohibido"
        FALSO = "Falso", "Producto falso o engañoso"
        PRECIO = "Precio", "Precio abusivo"
        OTRO = "Otro", "Otro motivo"

    class EstadoReporte(models.TextChoices):
        ABIERTO = "Abierto", "Abierto"
        PAUSADO = "Pausado", "Publicación pausada"
        DESCARTADO = "Descartado", "Descartado"

    Id_reporte = models.AutoField(primary_key=True, db_column="Id_reporte")
    Id_prod = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE,
        db_column="Id_prod",
        related_name="reportes",
    )
    Id_clie = models.ForeignKey(
        "app_cliente.Cliente",
        on_delete=models.CASCADE,
        db_column="Id_clie",
        related_name="reportes",
    )
    Motivo = models.CharField(max_length=12, choices=MotivoReporte.choices, db_column="Motivo")
    Detalle = models.TextField(blank=True, db_column="Detalle")
    Fecha = models.DateTimeField(auto_now_add=True, db_column="Fecha")
    Estado = models.CharField(
        max_length=12,
        choices=EstadoReporte.choices,
        default=EstadoReporte.ABIERTO,
        db_column="Estado",
    )

    class Meta:
        db_table = "Reporte_Producto"
        ordering = ("-Fecha",)
        constraints = [
            models.UniqueConstraint(
                fields=("Id_prod", "Id_clie"),
                name="uq_reporte_producto_cliente",
            ),
        ]

    def __str__(self):
        return f"Reporte {self.Id_reporte} · {self.Id_prod}"
