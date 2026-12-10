import re

from django import forms


class CheckoutForm(forms.Form):
    """Datos de envío y de la tarjeta simulada.

    Los cuatro campos de tarjeta se validan en formato y nunca se guardan:
    `shipping_data()` es lo único que llega al pedido.
    """

    full_name = forms.CharField(label="Nombre completo", max_length=120)
    phone = forms.CharField(label="Teléfono", max_length=32)
    address = forms.CharField(
        label="Dirección", widget=forms.Textarea(attrs={"rows": 3})
    )
    card_name = forms.CharField(label="Nombre en la tarjeta", max_length=120)
    card_number = forms.CharField(label="Número de tarjeta", max_length=23)
    card_expiry = forms.CharField(label="Vencimiento", max_length=5)
    card_cvv = forms.CharField(label="CVV", max_length=4)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre, field in self.fields.items():
            clases = "field-input"
            if nombre in {"card_number", "card_expiry", "card_cvv"}:
                clases = f"{clases} field-input--mono"
            field.widget.attrs["class"] = clases

        self.fields["phone"].widget.attrs["inputmode"] = "tel"
        self.fields["card_number"].widget.attrs.update(
            {
                "inputmode": "numeric",
                "autocomplete": "cc-number",
                "placeholder": "0000 0000 0000 0000",
            }
        )
        self.fields["card_expiry"].widget.attrs.update(
            {
                "inputmode": "numeric",
                "autocomplete": "cc-exp",
                "placeholder": "MM/AA",
                "data-card-expiry": "true",
            }
        )
        self.fields["card_cvv"].widget.attrs.update(
            {"inputmode": "numeric", "autocomplete": "cc-csc", "placeholder": "123"}
        )

    def clean_card_number(self):
        numero = "".join(self.cleaned_data["card_number"].split())
        if not numero.isdigit() or len(numero) != 16:
            raise forms.ValidationError("Ingresá los 16 dígitos de la tarjeta.")
        return numero

    def clean_card_expiry(self):
        vencimiento = (self.cleaned_data["card_expiry"] or "").strip()
        if re.fullmatch(r"\d{4}", vencimiento):
            vencimiento = f"{vencimiento[:2]}/{vencimiento[2:]}"
        if not re.fullmatch(r"(0[1-9]|1[0-2])/\d{2}", vencimiento):
            raise forms.ValidationError("Usá el formato MM/AA.")
        return vencimiento

    def clean_card_cvv(self):
        cvv = (self.cleaned_data["card_cvv"] or "").strip()
        if not re.fullmatch(r"\d{3,4}", cvv):
            raise forms.ValidationError("El CVV tiene 3 o 4 dígitos.")
        return cvv

    def shipping_data(self) -> dict:
        return {
            campo: self.cleaned_data[campo]
            for campo in ("full_name", "phone", "address")
        }
