from django.db import models

from pr_marketplace.model_fields import MySQLFloatField


class Envio(models.Model):
    class EstadoEnvio(models.TextChoices):
        SIN_ASIGNAR = "Sin_asignar", "Sin asignar"
        REPARTIDOR_ASIGNADO = "Repartidor_asignado", "Repartidor asignado"
        RECOGIDO = "Recogido", "Recogido"
        EN_CAMINO = "En_camino", "En camino"
        ENTREGADO = "Entregado", "Entregado"
        NOVEDAD = "Novedad", "Novedad"

    Id_Envio = models.AutoField(primary_key=True, db_column="Id_Envio")
    Distancia_km = MySQLFloatField(db_column="Distancia_km")
    Costo_Envio = MySQLFloatField(db_column="Costo_Envio")
    Direccion_Entrega = models.CharField(
        max_length=200,
        db_column="Direccion_Entrega",
    )
    Id_Pedido = models.OneToOneField(
        "app_pedido.Pedido",
        to_field="Id_pedido",
        on_delete=models.PROTECT,
        db_column="Id_Pedido",
        related_name="envio",
    )
    Id_Repartidor = models.ForeignKey(
        "app_repartidor.Repartidor",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        db_column="Id_Repartidor",
        related_name="envios",
    )
    # EXTRA: estado interno del flujo de entrega.
    Estado_envio = models.CharField(
        max_length=24,
        choices=EstadoEnvio.choices,
        default=EstadoEnvio.SIN_ASIGNAR,
    )
    # EXTRA: código impreso en la etiqueta que el repartidor valida al recoger.
    Codigo_paquete = models.CharField(max_length=8, blank=True, db_column="Codigo_paquete")
    Intentos = models.PositiveSmallIntegerField(default=0, db_column="Intentos")
    Fecha_entrega = models.DateTimeField(null=True, blank=True, db_column="Fecha_entrega")

    class Meta:
        db_table = "Envio"

    def __str__(self):
        return f"Envío {self.Id_Envio}"
