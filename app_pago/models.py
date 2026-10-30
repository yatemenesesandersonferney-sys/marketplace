from django.db import models

from pr_marketplace.model_fields import MySQLDoubleField


class Pago(models.Model):
    Id_Pago = models.AutoField(primary_key=True, db_column="Id_Pago")
    Met = models.CharField(max_length=50, db_column="Met")
    Fec = models.DateField(db_column="Fec")
    Val = MySQLDoubleField(db_column="Val")

    class Meta:
        db_table = "Pago"

    def __str__(self):
        return f"Pago {self.Id_Pago}"
