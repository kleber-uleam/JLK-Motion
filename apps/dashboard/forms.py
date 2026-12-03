from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory

from apps.catalog.models import Product, ProductSize


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "name",
            "slug",
            "description",
            "price",
            "promo_price",
            "image",
            "category",
            "is_active",
        ]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "field-input"
        for nombre in ("price", "promo_price"):
            self.fields[nombre].widget.attrs["class"] = "field-input field-input--mono"
            self.fields[nombre].widget.attrs.update(
                {"min": "0", "step": "0.01", "inputmode": "decimal"}
            )


class ProductSizeForm(forms.ModelForm):
    class Meta:
        model = ProductSize
        fields = ["size", "stock"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["size"].widget.attrs["class"] = "field-input field-input--mono"
        self.fields["stock"].widget.attrs.update(
            {
                "class": "field-input field-input--mono",
                "min": "0",
                "inputmode": "numeric",
            }
        )


class BaseProductSizeFormSet(BaseInlineFormSet):
    """Evita dos filas para la misma talla en el mismo producto."""

    def clean(self):
        # La unicidad del modelo corre en `super().clean()` y daría un mensaje
        # genérico; la talla repetida se detecta antes para explicarla mejor.
        vistas = set()
        for form in self.forms:
            if not form.cleaned_data or form.cleaned_data.get("DELETE"):
                continue
            talla = form.cleaned_data.get("size")
            if talla is None:
                continue
            if talla.pk in vistas:
                raise forms.ValidationError(
                    "Hay dos filas con la misma talla: elegí cada talla una sola vez."
                )
            vistas.add(talla.pk)

        super().clean()


ProductSizeFormSet = inlineformset_factory(
    Product,
    ProductSize,
    form=ProductSizeForm,
    formset=BaseProductSizeFormSet,
    fields=["size", "stock"],
    extra=4,
    can_delete=True,
)
