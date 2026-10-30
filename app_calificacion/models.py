from django.db import models


class Calificacion(models.Model):
    Id_calificacion = models.AutoField(
        primary_key=True,
        db_column="Id_calificacion",
    )
    Puntuacion = models.IntegerField(db_column="Puntuacion")
    Comentario = models.TextField(db_column="Comentario")
    Fecha = models.DateField(db_column="Fecha")
    Id_pedido = models.ForeignKey(
        "app_pedido.Pedido",
        on_delete=models.PROTECT,
        db_column="Id_pedido",
        related_name="calificaciones",
    )
    Id_cliente = models.ForeignKey(
        "app_cliente.Cliente",
        on_delete=models.PROTECT,
        db_column="Id_cliente",
        related_name="calificaciones",
    )
    Id_repartidor = models.ForeignKey(
        "app_repartidor.Repartidor",
        on_delete=models.PROTECT,
        db_column="Id_repartidor",
        related_name="calificaciones",
    )

    class Meta:
        db_table = "Calificacion"

    def __str__(self):
        return f"Calificación {self.Id_calificacion}: {self.Puntuacion}"


class OpinionProducto(models.Model):
    # EXTRA: opinión de cliente asociada al producto del catálogo.
    Id_opinion = models.AutoField(primary_key=True)
    Puntuacion = models.IntegerField()
    Comentario = models.TextField()
    Fecha = models.DateField(auto_now_add=True)
    Id_prod = models.ForeignKey(
        "app_producto.Producto",
        on_delete=models.CASCADE,
        related_name="opiniones",
    )
    Id_clie = models.ForeignKey(
        "app_cliente.Cliente",
        on_delete=models.CASCADE,
        related_name="opiniones",
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(Puntuacion__gte=1, Puntuacion__lte=5),
                name="ck_opinion_producto_puntuacion",
            ),
            models.UniqueConstraint(
                fields=("Id_prod", "Id_clie"),
                name="uq_opinion_producto_cliente",
            ),
        ]
        ordering = ("-Fecha",)

    def __str__(self):
        return f"Opinión {self.Puntuacion}/5"
