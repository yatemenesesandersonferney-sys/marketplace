from django import forms


class CalificacionForm(forms.Form):
    Puntuacion = forms.IntegerField(
        min_value=1,
        max_value=5,
        label="Puntuación (1 a 5)",
    )
    Comentario = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4}),
        label="Comentario",
    )
