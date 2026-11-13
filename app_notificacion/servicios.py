import logging

from django.conf import settings
from django.core.mail import send_mail

from app_notificacion.models import Notificacion

logger = logging.getLogger(__name__)


def notificar(usuario, titulo, mensaje, enlace="", correo=False):
    """Registra una notificación interna y, si se pide, también la envía por correo."""
    notificacion = Notificacion.objects.create(
        Id_usuario=usuario,
        Titulo=titulo,
        Mensaje=mensaje,
        Enlace=enlace,
    )
    if correo and usuario.Correo:
        try:
            send_mail(
                f"MarketExpress · {titulo}",
                mensaje,
                settings.DEFAULT_FROM_EMAIL,
                [usuario.Correo],
            )
        except Exception:
            logger.exception("No se pudo enviar el correo de notificación a %s", usuario.pk)
    return notificacion


def notificar_administradores(titulo, mensaje, enlace=""):
    from app_usuario.models import Usuario

    administradores = Usuario.objects.filter(TD="Administrador", Estado="Activo")
    Notificacion.objects.bulk_create(
        Notificacion(Id_usuario=admin, Titulo=titulo, Mensaje=mensaje, Enlace=enlace)
        for admin in administradores
    )
