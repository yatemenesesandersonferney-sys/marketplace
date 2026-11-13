from app_notificacion.models import Notificacion


def notificaciones_context(request):
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {}
    pendientes = Notificacion.objects.filter(Id_usuario=request.user, Leida=False)
    return {
        "notificaciones_sin_leer": pendientes.count(),
        "notificaciones_recientes": Notificacion.objects.filter(Id_usuario=request.user)[:6],
    }
