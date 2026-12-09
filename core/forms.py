from django import forms

from .models import SECUENCIA_MINIMA_LOCAL, Qualification
from .servicios import CAMPOS_CLAVE

# Una celda de texto que empieza con estos caracteres puede ejecutarse como
# fórmula al abrir el dato en una planilla (inyección CSV, OWASP A05).
INICIO_DE_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def texto_seguro(valor: str, etiqueta: str) -> str:
    valor = (valor or "").strip()
    if valor.startswith(INICIO_DE_FORMULA):
        raise forms.ValidationError(f"{etiqueta} no puede comenzar con =, +, -, @ ni tabulación (posible fórmula).")
    return valor


class FiltroForm(forms.Form):
    mercado = forms.ChoiceField(label="Mercado", required=False, choices=[("", "Todos"), *Qualification.Market.choices])
    origen = forms.ChoiceField(label="Origen", required=False, choices=[("", "Todos"), *Qualification.Origin.choices])
    ejercicio = forms.IntegerField(label="Ejercicio", required=False, min_value=2000, max_value=2100)
    instrumento = forms.CharField(label="Instrumento (opcional)", required=False, max_length=50)


class DatosBasicosForm(forms.Form):
    """Paso 1 del ingreso: datos del evento de capital (HDU, historia 2).

    La carga masiva valida cada fila con este mismo formulario.
    Al modificar, los campos de la llave quedan bloqueados: identifican el
    evento y el servidor ignora cualquier valor enviado para ellos.
    """

    market = forms.ChoiceField(label="Mercado", choices=Qualification.Market.choices)
    fiscal_year = forms.IntegerField(label="Ejercicio", min_value=2000, max_value=2100)
    instrument = forms.CharField(label="Instrumento", max_length=50)
    payment_date = forms.DateField(
        label="Fecha de pago",
        input_formats=["%Y-%m-%d", "%d-%m-%Y"],
        widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
    )
    sequence = forms.IntegerField(
        label="Secuencia del evento (mayor a 10.000)",
        min_value=SECUENCIA_MINIMA_LOCAL + 1,
        error_messages={"min_value": "Debe ser mayor a 10.000."},
    )
    dividend_number = forms.IntegerField(label="Número de dividendo", min_value=0, initial=0)
    description = forms.CharField(label="Descripción", max_length=200, required=False)
    historical_value = forms.DecimalField(
        label="Valor histórico", min_value=0, max_digits=18, decimal_places=2, initial=0
    )
    isfut = forms.BooleanField(label="Acogido a ISFUT / ISIFT", required=False)
    update_factor = forms.DecimalField(
        label="Factor de actualización", min_value=0, max_digits=12, decimal_places=8, initial=0
    )

    def __init__(self, *args, bloquear_clave=False, **kwargs):
        super().__init__(*args, **kwargs)
        if bloquear_clave:
            for nombre in CAMPOS_CLAVE:
                self.fields[nombre].disabled = True
        for campo in self.fields.values():
            if campo.required:
                campo.widget.attrs["required"] = True
        # D-04: sin el atributo «min», el navegador no muestra su propio aviso
        # en su idioma; el servidor valida y responde en español junto al campo.
        self.fields["sequence"].widget.attrs.pop("min", None)

    def clean_instrument(self):
        return texto_seguro(self.cleaned_data["instrument"], "El instrumento").upper()

    def clean_description(self):
        return texto_seguro(self.cleaned_data["description"], "La descripción")


class CargaForm(forms.Form):
    archivo = forms.FileField(label="Archivo CSV")
