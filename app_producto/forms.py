from django import forms
from django.core.exceptions import ValidationError

from app_producto.models import Producto
from app_usuario.forms import validate_registration_image


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = (
            "Nom",
            "Prec",
            "Stock",
            "Desc_text",
            "Foto_url",
            "categoria",
            "mas_vendido",
            "envio_gratis",
        )
        labels = {
            "Nom": "Nombre",
            "Prec": "Precio",
            "Stock": "Existencias",
            "Desc_text": "Descripción",
            "Foto_url": "Foto del producto",
            "categoria": "Categoría",
            "mas_vendido": "Más vendido",
            "envio_gratis": "Envío gratis",
        }
        widgets = {
            "Foto_url": forms.ClearableFileInput(
                attrs={"accept": "image/*", "capture": "environment"}
            ),
            "Desc_text": forms.Textarea(attrs={"rows": 5}),
            "Prec": forms.NumberInput(attrs={"min": "100", "step": "100"}),
            "Stock": forms.NumberInput(attrs={"min": "0"}),
        }
        help_texts = {
            "Prec": "Precio en pesos colombianos, sin IVA.",
            "Foto_url": "JPG, PNG o WEBP de hasta 5 MB.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["Foto_url"].validators.append(validate_registration_image)

    def clean_Prec(self):
        precio = self.cleaned_data["Prec"]
        if precio is None or precio < 100:
            raise ValidationError("El precio mínimo es $100.")
        return precio

    def clean_Stock(self):
        stock = self.cleaned_data["Stock"]
        if stock is None or stock < 0:
            raise ValidationError("Las existencias no pueden ser negativas.")
        return stock

    def clean_Nom(self):
        return " ".join(self.cleaned_data["Nom"].split())
