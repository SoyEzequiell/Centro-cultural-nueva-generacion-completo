from django import forms
from django.contrib.auth.forms import PasswordChangeForm, PasswordResetForm, SetPasswordForm


class BootstrapMixin:
    """Aplica las clases de Bootstrap 5 a todos los widgets del formulario."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for campo in self.fields.values():
            w = campo.widget
            if isinstance(w, (forms.CheckboxInput, forms.RadioSelect, forms.CheckboxSelectMultiple)):
                clase = "form-check-input"
            elif isinstance(w, forms.Select):
                clase = "form-select"
            elif getattr(w, "input_type", "") == "color":
                clase = "form-control form-control-color"
            else:
                clase = "form-control"
            w.attrs["class"] = f'{w.attrs.get("class", "")} {clase}'.strip()


class ClaveForm(BootstrapMixin, PasswordChangeForm):
    pass


class RecuperarForm(BootstrapMixin, PasswordResetForm):
    pass


class NuevaClaveForm(BootstrapMixin, SetPasswordForm):
    pass
