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
    # EXTRA: momento en que el cliente confirma que recibió el pedido.
    Fecha_confirmacion_cliente = models.DateTimeField(
        null=True,
        blank=True,
        db_column="Fecha_confirmacion_cliente",
    )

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

    @property
    def cancelable(self):
        return self.Estado in (EstadoPedido.PENDIENTE, EstadoPedido.CONFIRMADO)

    @property
    def espera_confirmacion_cliente(self):
        return (
            self.Estado == EstadoPedido.ENTREGADO
            and self.Fecha_confirmacion_cliente is None
            and not hasattr(self, "reclamo")
        )


class Reclamo(models.Model):
    # EXTRA: disputa abierta por el cliente sobre un pedido.
    class MotivoReclamo(models.TextChoices):
        NO_ENTREGADO = "No_entregado", "No recibí el pedido"
        DEFECTUOSO = "Defectuoso", "Producto defectuoso o dañado"
        INCOMPLETO = "Incompleto", "Pedido incompleto"
        OTRO = "Otro", "Otro motivo"

    class EstadoReclamo(models.TextChoices):
        ABIERTO = "Abierto", "Abierto"
        REEMBOLSADO = "Reembolsado", "Reembolsado"
        RECHAZADO = "Rechazado", "Rechazado"

    Id_reclamo = models.AutoField(primary_key=True, db_column="Id_reclamo")
    Id_pedido = models.OneToOneField(
        Pedido,
        on_delete=models.PROTECT,
        db_column="Id_pedido",
        related_name="reclamo",
    )
    Motivo = models.CharField(max_length=14, choices=MotivoReclamo.choices, db_column="Motivo")
    Descripcion = models.TextField(db_column="Descripcion")
    Fecha = models.DateTimeField(auto_now_add=True, db_column="Fecha")
    Estado = models.CharField(
        max_length=12,
        choices=EstadoReclamo.choices,
        default=EstadoReclamo.ABIERTO,
        db_column="Estado",
    )
    Respuesta = models.TextField(blank=True, db_column="Respuesta")

    class Meta:
        db_table = "Reclamo"
        ordering = ("-Fecha",)

    def __str__(self):
        return f"Reclamo {self.Id_reclamo} · pedido {self.Id_pedido_id}"
