from django import forms
from django.contrib.auth.password_validation import validate_password

from .models import User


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


class WebLoginForm(BootstrapFormMixin, forms.Form):
    username = forms.CharField(label="Identifiant")
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class WebOTPForm(BootstrapFormMixin, forms.Form):
    otp = forms.CharField(
        label="Code de vérification",
        max_length=16,
        help_text="Code TOTP ou code de secours.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class CompteForm(BootstrapFormMixin, forms.Form):
    username = forms.CharField(label="Identifiant")
    password = forms.CharField(label="Mot de passe", widget=forms.PasswordInput)
    password_confirm = forms.CharField(
        label="Confirmer le mot de passe", widget=forms.PasswordInput
    )
    first_name = forms.CharField(label="Prénom", required=False)
    last_name = forms.CharField(label="Nom", required=False)
    email = forms.EmailField(label="Email", required=False)
    role = forms.ChoiceField(label="Rôle", choices=User.Role.choices)
    matricule = forms.CharField(label="Matricule (agent)", required=False)
    raison_sociale = forms.CharField(
        label="Raison sociale (client)", required=False
    )
    telephone = forms.CharField(label="Téléphone", required=False)
    adresse = forms.CharField(label="Adresse", required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()

    def clean_username(self):
        username = self.cleaned_data["username"]
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Cet identifiant est déjà utilisé.")
        return username

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        password_confirm = cleaned.get("password_confirm")
        if password and password_confirm and password != password_confirm:
            self.add_error(
                "password_confirm", "Les mots de passe ne correspondent pas."
            )
        if password:
            try:
                validate_password(password)
            except forms.ValidationError as error:
                self.add_error("password", error)

        role = cleaned.get("role")
        if role == User.Role.AGENT and not cleaned.get("matricule"):
            self.add_error("matricule", "Le matricule est requis pour un agent.")
        if role == User.Role.CLIENT and not cleaned.get("raison_sociale"):
            self.add_error(
                "raison_sociale", "La raison sociale est requise pour un client."
            )
        return cleaned
