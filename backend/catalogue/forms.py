from django import forms

from .models import Boisson, PointDepot


class BootstrapFormMixin:
    def _apply_bootstrap(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault("class", "form-select")
            elif isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "form-check-input")
            else:
                widget.attrs.setdefault("class", "form-control")


class BoissonForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Boisson
        fields = ["code", "nom", "type", "unite_vente", "prix_unitaire", "actif"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class PointDepotForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = PointDepot
        fields = [
            "client",
            "nom",
            "type",
            "adresse",
            "latitude",
            "longitude",
            "actif",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
