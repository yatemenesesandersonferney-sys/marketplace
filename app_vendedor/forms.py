from django import forms

from app_usuario.forms import clean_colombian_phone, registration_image_field


class RetiroDineroForm(forms.Form):
    monto = forms.DecimalField(
        min_value=1,
        max_digits=12,
        decimal_places=2,
        label="Monto a retirar",
    )


class EditarNegocioForm(forms.Form):
    nombre_negocio = forms.CharField(max_length=100, label="Nombre del negocio")
    direccion = forms.CharField(max_length=200, label="Dirección")
    telefono = forms.CharField(max_length=20, label="Teléfono")
    foto_perfil = registration_image_field("Foto del negocio")

    def clean_telefono(self):
        return clean_colombian_phone(self.cleaned_data["telefono"])
