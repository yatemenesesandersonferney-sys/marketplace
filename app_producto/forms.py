from django import forms

from app_producto.models import Producto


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
            "Desc_text": forms.Textarea(attrs={"rows": 4}),
        }
