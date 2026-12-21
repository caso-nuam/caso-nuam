
import re

from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


class SolicitarRecuperacionForm(forms.Form):
    """Solicita el correo registrado para recuperar la contraseña."""

    email = forms.EmailField(
        label="Correo electrónico",
        max_length=254,
        widget=forms.EmailInput(
            attrs={
                "autocomplete": "email",
                "placeholder": "Ingresa tu correo registrado",
            }
        ),
    )


class VerificarCodigoForm(forms.Form):
    """Valida el código de recuperación de ocho dígitos."""

    codigo = forms.RegexField(
        regex=r"^\d{8}$",
        label="Código de recuperación",
        error_messages={
            "invalid": "Ingresa un código válido de 8 dígitos.",
        },
        widget=forms.TextInput(
            attrs={
                "autocomplete": "one-time-code",
                "inputmode": "numeric",
                "maxlength": "8",
                "placeholder": "00000000",
            }
        ),
    )


class NuevaContrasenaForm(forms.Form):
    """Valida y confirma la nueva contraseña."""

    nueva_contrasena = forms.CharField(
        label="Nueva contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "placeholder": "Ingresa tu nueva contraseña",
            }
        ),
    )

    confirmar_contrasena = forms.CharField(
        label="Confirmar contraseña",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "placeholder": "Repite tu nueva contraseña",
            }
        ),
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_nueva_contrasena(self):
        password = self.cleaned_data["nueva_contrasena"]

        if len(password) < 12:
            raise ValidationError(
                "La contraseña debe tener al menos 12 caracteres."
            )

        if not re.search(r"[A-Z]", password):
            raise ValidationError(
                "Debe incluir al menos una letra mayúscula."
            )

        if not re.search(r"[a-z]", password):
            raise ValidationError(
                "Debe incluir al menos una letra minúscula."
            )

        if not re.search(r"\d", password):
            raise ValidationError(
                "Debe incluir al menos un número."
            )

        if not re.search(r"[^A-Za-z0-9]", password):
            raise ValidationError(
                "Debe incluir al menos un símbolo."
            )

        if self.user is not None:
            validate_password(password, user=self.user)

        return password

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get("nueva_contrasena")
        confirmation = cleaned_data.get("confirmar_contrasena")

        if password and confirmation and password != confirmation:
            self.add_error(
                "confirmar_contrasena",
                "Las contraseñas no coinciden.",
            )
