from django.db import models


class Notificacion(models.Model):
    # Implementa la interfaz Servicio_Notificaciones del diagrama de clases.
    Id_notificacion = models.AutoField(primary_key=True, db_column="Id_notificacion")
    Id_usuario = models.ForeignKey(
        "app_usuario.Usuario",
        on_delete=models.CASCADE,
        db_column="Id_usuario",
        related_name="notificaciones",
    )
    Titulo = models.CharField(max_length=120, db_column="Titulo")
    Mensaje = models.TextField(db_column="Mensaje")
    Enlace = models.CharField(max_length=255, blank=True, db_column="Enlace")
    Fecha = models.DateTimeField(auto_now_add=True, db_column="Fecha")
    Leida = models.BooleanField(default=False, db_column="Leida")

    class Meta:
        db_table = "Notificacion"
        ordering = ("-Fecha", "-Id_notificacion")
        indexes = [
            models.Index(fields=("Id_usuario", "Leida"), name="ix_notificacion_usuario"),
        ]

    def __str__(self):
        return f"{self.Titulo} → {self.Id_usuario_id}"
