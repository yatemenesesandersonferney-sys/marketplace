from django import forms

from app_cliente.models import Cliente
from app_pedido.models import Reclamo
from app_producto.models import ReporteProducto
from app_usuario.forms import clean_colombian_phone, validate_registration_image


class RegistroClienteForm(forms.Form):
    nombre = forms.CharField(max_length=100, label="Nombre completo")
    correo = forms.EmailField(max_length=100, label="Correo electrónico")
    telefono = forms.CharField(max_length=20, label="Teléfono")
    direccion = forms.CharField(max_length=200, label="Dirección de entrega")
    contrasena = forms.CharField(
        min_length=8,
        widget=forms.PasswordInput,
        label="Contraseña",
    )


class PerfilClienteForm(forms.ModelForm):
    telefono = forms.CharField(max_length=20, label="Teléfono")

    class Meta:
        model = Cliente
        fields = ("Dire", "Foto_perfil")
        labels = {"Dire": "Dirección de entrega", "Foto_perfil": "Foto de perfil"}
        widgets = {
            "Foto_perfil": forms.ClearableFileInput(
                attrs={"accept": "image/*", "capture": "environment"}
            )
        }

    def __init__(self, *args, usuario, **kwargs):
        self.usuario = usuario
        super().__init__(*args, **kwargs)
        self.fields["telefono"].initial = usuario.Telefono
        self.fields["Foto_perfil"].validators.append(validate_registration_image)

    def clean_telefono(self):
        return clean_colombian_phone(self.cleaned_data["telefono"])

    def save(self, commit=True):
        cliente = super().save(commit=False)
        self.usuario.Telefono = self.cleaned_data["telefono"]
        if commit:
            self.usuario.save(update_fields=("Telefono",))
            cliente.save()
        return cliente


class OpinionProductoForm(forms.Form):
    PUNTUACIONES = ((1, "1"), (2, "2"), (3, "3"), (4, "4"), (5, "5"))
    Puntuacion = forms.TypedChoiceField(
        choices=PUNTUACIONES,
        coerce=int,
        empty_value=None,
        required=False,
        widget=forms.RadioSelect,
        label="Calificación",
    )
    Comentario = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
        label="Tu comentario",
    )

    def __init__(self, *args, ya_puntuo=False, **kwargs):
        super().__init__(*args, **kwargs)
        # Quien ya dio sus estrellas solo puede agregar comentarios.
        if ya_puntuo:
            del self.fields["Puntuacion"]

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get("Puntuacion") and not cleaned_data.get("Comentario"):
            raise forms.ValidationError(
                "Escribe un comentario." if "Puntuacion" not in self.fields
                else "Elige tus estrellas o escribe un comentario."
            )
        return cleaned_data


class ReporteProductoForm(forms.ModelForm):
    class Meta:
        model = ReporteProducto
        fields = ("Motivo", "Detalle")
        labels = {"Motivo": "Motivo", "Detalle": "Detalle (opcional)"}
        widgets = {"Detalle": forms.Textarea(attrs={"rows": 3})}


class ReclamoForm(forms.ModelForm):
    class Meta:
        model = Reclamo
        fields = ("Motivo", "Descripcion")
        labels = {"Motivo": "¿Qué pasó?", "Descripcion": "Cuéntanos los detalles"}
        widgets = {"Descripcion": forms.Textarea(attrs={"rows": 4})}
