from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models

from pr_marketplace.model_fields import MySQLEnumField


class EstadoUsuario(models.TextChoices):
    ACTIVO = "Activo", "Activo"
    INACTIVO = "Inactivo", "Inactivo"
    BLOQUEADO = "Bloqueado", "Bloqueado"
    PENDIENTE = "Pendiente", "Pendiente"


class TipoUsuario(models.TextChoices):
    CLIENTE = "Cliente", "Cliente"
    VENDEDOR = "Vendedor", "Vendedor"
    REPARTIDOR = "Repartidor", "Repartidor"
    ADMINISTRADOR = "Administrador", "Administrador"


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, Correo, password=None, **extra_fields):
        if not Correo:
            raise ValueError("El correo es obligatorio.")
        correo = self.normalize_email(Correo)
        usuario = self.model(Correo=correo, **extra_fields)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_superuser(self, Correo, password=None, **extra_fields):
        extra_fields.setdefault("TD", TipoUsuario.ADMINISTRADOR)
        extra_fields.setdefault("Estado", EstadoUsuario.ACTIVO)
        usuario = self.create_user(Correo, password, **extra_fields)
        usuario.is_superuser = True
        usuario.save(update_fields=["is_superuser"])
        return usuario


class Usuario(AbstractBaseUser, PermissionsMixin):
    Id_usuario = models.AutoField(primary_key=True, db_column="Id_usuario")
    Nombre = models.CharField(max_length=100, db_column="Nombre")
    Correo = models.CharField(max_length=100, unique=True, db_column="Correo")
    password = models.CharField(
        max_length=255,
        db_column="Contrasena",
        verbose_name="contraseña",
    )
    Telefono = models.CharField(max_length=20, db_column="Telefono")
    Fecha_registro = models.DateField(auto_now_add=True, db_column="Fecha_registro")
    Estado = MySQLEnumField(
        max_length=9,
        choices=EstadoUsuario.choices,
        default=EstadoUsuario.ACTIVO,
        db_column="Estado",
    )
    Genero = models.CharField(max_length=20, blank=True, db_column="Genero")
    TD = MySQLEnumField(
        max_length=13,
        choices=TipoUsuario.choices,
        default=TipoUsuario.CLIENTE,
        db_column="TD",
    )
    groups = models.ManyToManyField(
        "auth.Group",
        blank=True,
        related_name="usuarios_marketplace",
        related_query_name="usuario_marketplace",
    )
    user_permissions = models.ManyToManyField(
        "auth.Permission",
        blank=True,
        related_name="usuarios_marketplace",
        related_query_name="usuario_marketplace",
    )
    is_superuser = models.BooleanField(default=False)
    # EXTRA: motivo registrado por el administrador al bloquear la cuenta.
    Motivo_bloqueo = models.TextField(blank=True, default="", db_column="Motivo_bloqueo")

    objects = UsuarioManager()

    USERNAME_FIELD = "Correo"
    REQUIRED_FIELDS = ["Nombre", "Telefono"]

    class Meta:
        db_table = "Usuario"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    Estado__in=("Activo", "Inactivo", "Bloqueado", "Pendiente")
                ),
                name="ck_usuario_estado_valido",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    TD__in=("Cliente", "Vendedor", "Repartidor", "Administrador")
                ),
                name="ck_usuario_td_valido",
            ),
        ]

    @property
    def is_active(self):
        return self.Estado not in ("Inactivo", "Bloqueado")

    @property
    def is_staff(self):
        return self.is_superuser or self.TD == TipoUsuario.ADMINISTRADOR

    @property
    def es_administrador(self):
        return self.is_superuser or self.TD == TipoUsuario.ADMINISTRADOR

    @property
    def puede_entrar_admin(self):
        # El administrador entra como cliente y el escudo rojo le pide la clave privada.
        return self.es_administrador or self.TD == TipoUsuario.CLIENTE

    def get_full_name(self):
        return self.Nombre

    def get_short_name(self):
        return self.Nombre.split()[0]

    def __str__(self):
        return self.Nombre
