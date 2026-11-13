from app_usuario.decorators import rol_requerido

# Exige cuenta de administrador activa y, además, la clave privada de acceso.
acceso_administrador_requerido = rol_requerido("Administrador")
