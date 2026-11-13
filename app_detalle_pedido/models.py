from django.db import models

from pr_marketplace.model_fields import MySQLFloatField


class DetallePedido(models.Model):
    Id_detalle = models.AutoField(primary_key=True, db_column="Id_detalle")
    Id_pedido = models.ForeignKey(
        "app_pedido.Pedido",
        on_delete=models.PROTECT,
        db_column="Id_pedido",
        related_name="detalles",
    )
    Id_producto = models.ForeignKey(
        "app_producto.Producto",
        to_field="Id_prod",
        on_delete=models.PROTECT,
        db_column="Id_producto",
        related_name="detalles_pedido",
    )
    Cantidad = models.IntegerField(db_column="Cantidad")
    Precio_unitario = MySQLFloatField(db_column="Precio_unitario")
    Subtotal = MySQLFloatField(db_column="Subtotal")

    class Meta:
        db_table = "Detalle_Pedido"

    def __str__(self):
        return f"Detalle {self.Id_detalle}"
