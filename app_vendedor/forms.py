import re

from django import forms
from django.core.exceptions import ValidationError

from app_usuario.forms import clean_colombian_phone, registration_image_field


class RetiroDineroForm(forms.Form):
    monto = forms.DecimalField(
        min_value=1,
        max_digits=12,
        decimal_places=2,
        label="Monto a retirar",
    )


class EditarNegocioForm(forms.Form):
    BANCOS = (
        ("", "Selecciona tu banco"),
        ("Bancolombia", "Bancolombia"),
        ("Banco de Bogotá", "Banco de Bogotá"),
        ("Davivienda", "Davivienda"),
        ("BBVA", "BBVA"),
        ("Banco Agrario", "Banco Agrario"),
        ("Nequi", "Nequi"),
        ("Daviplata", "Daviplata"),
    )

    nombre_negocio = forms.CharField(max_length=100, label="Nombre del negocio")
    direccion = forms.CharField(max_length=200, label="Dirección")
    telefono = forms.CharField(max_length=20, label="Teléfono")
    foto_perfil = registration_image_field("Foto del negocio")
    banco = forms.ChoiceField(choices=BANCOS, required=False, label="Banco")
    cuenta_bancaria = forms.CharField(
        max_length=30,
        required=False,
        label="Número de cuenta",
        help_text="Aquí recibirás el dinero de tus retiros.",
    )

    def clean_telefono(self):
        return clean_colombian_phone(self.cleaned_data["telefono"])

    def clean_cuenta_bancaria(self):
        cuenta = re.sub(r"\D", "", self.cleaned_data.get("cuenta_bancaria", ""))
        if cuenta and not 6 <= len(cuenta) <= 20:
            raise ValidationError("El número de cuenta debe tener entre 6 y 20 dígitos.")
        return cuenta

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("cuenta_bancaria") and not cleaned_data.get("banco"):
            self.add_error("banco", "Selecciona el banco de la cuenta.")
        return cleaned_data
