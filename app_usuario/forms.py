import re
from pathlib import Path

from django import forms
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password
from PIL import Image, UnidentifiedImageError

from app_usuario.models import Usuario


MAX_IMAGE_SIZE = 5 * 1024 * 1024
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def clean_colombian_phone(value):
    digits = re.sub(r"\D", "", value)
    if digits.startswith("57") and len(digits) == 12:
        digits = digits[2:]
    if len(digits) != 10 or not digits.startswith("3"):
        raise ValidationError(
            "Ingresa un celular colombiano válido, por ejemplo 300 000 0000."
        )
    return digits


def validate_registration_image(uploaded):
    if uploaded.size > MAX_IMAGE_SIZE:
        raise ValidationError("La imagen no puede superar los 5 MB.")
    if Path(uploaded.name).suffix.lower() not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError("Usa una imagen JPG, PNG o WEBP.")
    try:
        uploaded.seek(0)
        with Image.open(uploaded) as image:
            if image.format not in {"JPEG", "PNG", "WEBP"}:
                raise ValidationError("Usa una imagen JPG, PNG o WEBP.")
            image.verify()
    except (
        Image.DecompressionBombError,
        UnidentifiedImageError,
        OSError,
        ValueError,
    ) as error:
        raise ValidationError("El archivo no es una imagen válida.") from error
    finally:
        uploaded.seek(0)


def registration_image_field(label, required=False):
    return forms.ImageField(
        label=label,
        required=required,
        validators=[validate_registration_image],
        widget=forms.ClearableFileInput(
            attrs={"accept": ".jpg,.jpeg,.png,.webp"}
        ),
    )


class RegistroForm(forms.Form):
    ROLES = (
        ("cliente", "Cliente"),
        ("vendedor", "Vendedor"),
        ("repartidor", "Repartidor"),
    )
    role = forms.ChoiceField(
        choices=ROLES,
        label="Tipo de cuenta",
        widget=forms.HiddenInput(),
    )
    nombre = forms.CharField(max_length=100, label="Nombre completo")
    nombre_negocio = forms.CharField(max_length=100, label="Nombre del negocio")
    nit_rut = forms.CharField(
        max_length=30,
        label="NIT o RUT",
        help_text="Número que aparece en el documento que vas a adjuntar.",
    )
    calle = forms.CharField(max_length=150, label="Calle")
    numero = forms.CharField(max_length=20, label="Número")
    ciudad = forms.CharField(max_length=80, label="Ciudad")
    telefono = forms.CharField(max_length=20, label="Teléfono")
    correo = forms.EmailField(max_length=100, label="Correo electrónico")
    contrasena = forms.CharField(
        min_length=8,
        widget=forms.PasswordInput,
        label="Contraseña",
    )
    direccion = forms.CharField(max_length=200, label="Dirección de entrega")
    foto_perfil = registration_image_field("Foto de perfil")
    rut_imagen = registration_image_field("Foto del RUT/NIT", required=True)
    documento_imagen = registration_image_field(
        "Foto de documento de identidad", required=True
    )
    tipo_vehiculo = forms.ChoiceField(
        choices=(
            ("", "Selecciona un vehículo"),
            ("moto", "Moto"),
            ("bicicleta", "Bicicleta"),
            ("carro", "Carro"),
        ),
        label="Tipo de vehículo",
    )
    placa = forms.CharField(max_length=20, required=False, label="Placa")
    licencia_imagen = registration_image_field("Foto de la licencia de conducción")
    soat_imagen = registration_image_field("Foto del SOAT")

    CAMPOS_POR_ROL = {
        "cliente": {
            "role", "nombre", "telefono", "correo", "contrasena",
            "direccion",
        },
        "vendedor": {
            "role", "nombre_negocio", "nit_rut", "calle", "numero", "ciudad",
            "telefono", "correo", "contrasena", "foto_perfil",
            "rut_imagen",
        },
        "repartidor": {
            "role", "nombre", "telefono", "correo", "contrasena",
            "foto_perfil", "documento_imagen", "tipo_vehiculo", "placa",
            "licencia_imagen", "soat_imagen",
        },
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        selected_role = (
            self.data.get("role")
            if self.is_bound
            else self.initial.get("role", "cliente")
        )
        self.selected_role = (
            selected_role
            if selected_role in self.CAMPOS_POR_ROL
            else "cliente"
        )
        for field_name in set(self.fields) - self.CAMPOS_POR_ROL[self.selected_role]:
            self.fields.pop(field_name)
        if "role" in self.fields:
            self.fields["role"].initial = self.selected_role
        ejemplos = {
            "nombre": "Nombre y apellido",
            "nombre_negocio": "Nombre de tu tienda",
            "nit_rut": "900123456-7",
            "calle": "Calle 10",
            "numero": "12-34",
            "ciudad": "Popayán",
            "telefono": "300 000 0000",
            "correo": "tu@correo.com",
            "contrasena": "Mínimo 8 caracteres",
            "direccion": "Calle 5 # 10-20, barrio",
            "placa": "ABC12D",
        }
        for nombre, ejemplo in ejemplos.items():
            if nombre in self.fields:
                self.fields[nombre].widget.attrs.setdefault("placeholder", ejemplo)

    def clean_telefono(self):
        return clean_colombian_phone(self.cleaned_data["telefono"])

    def clean_correo(self):
        correo = self.cleaned_data["correo"].strip().lower()
        if Usuario.objects.filter(Correo__iexact=correo).exists():
            raise ValidationError("Ya existe una cuenta con este correo.")
        return correo

    def clean_contrasena(self):
        contrasena = self.cleaned_data["contrasena"]
        user = Usuario(
            Correo=self.data.get("correo", ""),
            Nombre=self.data.get("nombre", "")
            or self.data.get("nombre_negocio", ""),
        )
        validate_password(contrasena, user=user)
        return contrasena

    def clean(self):
        cleaned_data = super().clean()
        if (
            self.selected_role == "repartidor"
            and cleaned_data.get("tipo_vehiculo") in {"moto", "carro"}
            and not cleaned_data.get("placa", "").strip()
        ):
            self.add_error("placa", "La placa es obligatoria para este vehículo.")
        if self.selected_role == "repartidor" and cleaned_data.get("tipo_vehiculo") in {"moto", "carro"}:
            for campo in ("licencia_imagen", "soat_imagen"):
                if not cleaned_data.get(campo) and campo not in self.errors:
                    self.add_error(campo, "Este documento es obligatorio para motos y carros.")
        return cleaned_data

    def clean_nit_rut(self):
        valor = re.sub(r"[^0-9-]", "", self.cleaned_data["nit_rut"])
        if len(re.sub(r"\D", "", valor)) < 6:
            raise ValidationError("Ingresa un NIT o RUT válido.")
        return valor


class LoginForm(forms.Form):
    correo = forms.CharField(
        max_length=100,
        label="Correo o celular",
        widget=forms.TextInput(attrs={"autocomplete": "username", "autofocus": True}),
    )
    contrasena = forms.CharField(
        widget=forms.PasswordInput,
        label="Contraseña",
    )


class RecuperarContrasenaForm(forms.Form):
    correo = forms.EmailField(max_length=100, label="Correo electrónico")


class RestablecerContrasenaForm(forms.Form):
    contrasena = forms.CharField(
        min_length=8,
        widget=forms.PasswordInput,
        label="Nueva contraseña",
    )
    confirmar = forms.CharField(
        min_length=8,
        widget=forms.PasswordInput,
        label="Confirmar contraseña",
    )

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("contrasena") != cleaned_data.get("confirmar"):
            self.add_error("confirmar", "Las contraseñas no coinciden.")
        return cleaned_data
