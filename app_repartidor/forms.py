from django import forms

from app_usuario.forms import clean_colombian_phone, registration_image_field


class EditarPerfilRepartidorForm(forms.Form):
    nombre = forms.CharField(max_length=100, label="Nombre completo")
    telefono = forms.CharField(max_length=20, label="Teléfono")
    tipo_vehiculo = forms.ChoiceField(
        choices=(
            ("Moto", "Moto"),
            ("Bicicleta", "Bicicleta"),
            ("Carro", "Carro"),
        ),
        label="Tipo de vehículo",
    )
    placa = forms.CharField(max_length=50, required=False, label="Placa")
    foto_perfil = registration_image_field("Foto de perfil")

    def clean_telefono(self):
        return clean_colombian_phone(self.cleaned_data["telefono"])

    def clean(self):
        cleaned_data = super().clean()
        if (
            cleaned_data.get("tipo_vehiculo") in {"Moto", "Carro"}
            and not cleaned_data.get("placa", "").strip()
        ):
            self.add_error("placa", "La placa es obligatoria para este vehículo.")
        return cleaned_data
