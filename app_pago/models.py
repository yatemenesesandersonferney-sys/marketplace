from django.db import models

from pr_marketplace.model_fields import MySQLDoubleField


class Pago(models.Model):
    class EstadoPago(models.TextChoices):
        APROBADO = "Aprobado", "Aprobado"
        ANULADO = "Anulado", "Anulado"
        REEMBOLSADO = "Reembolsado", "Reembolsado"

    Id_Pago = models.AutoField(primary_key=True, db_column="Id_Pago")
    Met = models.CharField(max_length=50, db_column="Met")
    Fec = models.DateField(db_column="Fec")
    Val = MySQLDoubleField(db_column="Val")
    # EXTRA: permite registrar anulaciones y reembolsos.
    Estado = models.CharField(
        max_length=12,
        choices=EstadoPago.choices,
        default=EstadoPago.APROBADO,
        db_column="Estado",
    )

    class Meta:
        db_table = "Pago"

    def __str__(self):
        return f"Pago {self.Id_Pago}"
