from django import forms

from app_calificacion.models import OpinionProducto
from app_cliente.models import Cliente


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

    def save(self, commit=True):
        cliente = super().save(commit=False)
        self.usuario.Telefono = self.cleaned_data["telefono"]
        if commit:
            self.usuario.save(update_fields=("Telefono",))
            cliente.save()
        return cliente


class OpinionProductoForm(forms.ModelForm):
    PUNTUACIONES = ((1, "1"), (2, "2"), (3, "3"), (4, "4"), (5, "5"))
    Puntuacion = forms.ChoiceField(
        choices=PUNTUACIONES,
        widget=forms.RadioSelect,
        label="Calificación",
    )

    class Meta:
        model = OpinionProducto
        fields = ("Puntuacion", "Comentario")
        labels = {"Comentario": "¿Qué te pareció el producto?"}
        widgets = {"Comentario": forms.Textarea(attrs={"rows": 4})}
