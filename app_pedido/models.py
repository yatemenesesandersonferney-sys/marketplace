from django.db import models

from pr_marketplace.model_fields import MySQLEnumField, MySQLFloatField


class EstadoPedido(models.TextChoices):
    PENDIENTE = "Pendiente", "Pendiente"
    CONFIRMADO = "Confirmado", "Confirmado"
    PREPARANDO = "Preparando", "Preparando"
    LISTO = "Listo", "Listo"
    EN_CAMINO = "En_camino", "En_camino"
    ENTREGADO = "Entregado", "Entregado"
    CANCELADO = "Cancelado", "Cancelado"


class Pedido(models.Model):
    Id_pedido = models.AutoField(primary_key=True, db_column="Id_pedido")
    Fecha = models.DateField(db_column="Fecha")
    Total = MySQLFloatField(db_column="Total")
    Estado = MySQLEnumField(
        max_length=10,
        choices=EstadoPedido.choices,
        db_column="Estado",
    )
    Id_clie = models.ForeignKey(
        "app_cliente.Cliente",
        on_delete=models.PROTECT,
        db_column="Id_clie",
        related_name="pedidos",
    )
    Id_pago = models.OneToOneField(
        "app_pago.Pago",
        to_field="Id_Pago",
        on_delete=models.PROTECT,
        db_column="Id_pago",
        related_name="pedido",
    )
    # EXTRA: datos operativos requeridos para la entrega del pedido.
    Codigo_entrega = models.CharField(max_length=6, blank=True, db_column="Codigo_entrega")
    Foto_entrega = models.ImageField(
        upload_to="entregas/",
        max_length=255,
        blank=True,
        db_column="Foto_entrega",
    )
    Motivo_novedad = models.TextField(blank=True, db_column="Motivo_novedad")

    class Meta:
        db_table = "Pedido"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    Estado__in=(
                        "Pendiente",
                        "Confirmado",
                        "Preparando",
                        "Listo",
                        "En_camino",
                        "Entregado",
                        "Cancelado",
                    )
                ),
                name="ck_pedido_estado_valido",
            ),
        ]

    def __str__(self):
        return f"Pedido {self.Id_pedido}"
