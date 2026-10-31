from django.db import models


class Vendedor(models.Model):
    Id_ven = models.OneToOneField("app_usuario.Usuario",to_field="Id_usuario",on_delete=models.PROTECT,primary_key=True,db_column="Id_ven",related_name="vendedor",)
    Nom_Nego = models.CharField(max_length=100, db_column="Nom_Nego")
    Dire_Nego = models.CharField(max_length=200, db_column="Dire_Nego")
    Foto_Perf = models.CharField(max_length=255, db_column="Foto_Perf")
    # EXTRA: datos requeridos por el panel de vendedor.
    verificado = models.BooleanField(default=False)
    nit_rut = models.CharField(max_length=30, blank=True)
    rut_foto_url = models.CharField(max_length=255, blank=True)
    saldo = models.FloatField(default=0)
    banco = models.CharField(max_length=60, blank=True, default="")
    cuenta_bancaria = models.CharField(max_length=30, blank=True, default="")

    class Meta:
        db_table = "Vendedor"

    def __str__(self):
        return self.Nom_Nego


class RetiroDinero(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "Pendiente", "Pendiente"
        APROBADO = "Aprobado", "Aprobado"
        RECHAZADO = "Rechazado", "Rechazado"

    vendedor = models.ForeignKey(
        Vendedor,
        on_delete=models.PROTECT,
        related_name="retiros",
    )
    monto = models.FloatField()
    fecha = models.DateField(auto_now_add=True)
    estado = models.CharField(
        max_length=10,
        choices=Estado.choices,
        default=Estado.PENDIENTE,
    )

    class Meta:
        ordering = ("-fecha", "-id")

    def __str__(self):
        return f"Retiro #{self.pk} · {self.monto}"
