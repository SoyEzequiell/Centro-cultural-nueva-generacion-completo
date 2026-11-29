import re

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from core.models import Categoria, TipoSolicitud
from cuentas.forms import BootstrapMixin
from cuentas.roles import ROLES

from .models import Configuracion

User = get_user_model()
LOGO_MAX_BYTES = 2 * 1024 * 1024
LOGO_FORMATOS = {"PNG", "JPEG", "WEBP", "GIF"}


class MarcaForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Configuracion
        fields = ["nombre", "subtitulo", "eslogan", "logo_claro", "logo_oscuro",
                  "color_primario", "color_acento", "tema_predeterminado"]
        widgets = {"color_primario": forms.TextInput(attrs={"type": "color"}),
                   "color_acento": forms.TextInput(attrs={"type": "color"}),
                   "logo_claro": forms.ClearableFileInput(attrs={"accept": "image/png,image/jpeg,image/webp"}),
                   "logo_oscuro": forms.ClearableFileInput(attrs={"accept": "image/png,image/jpeg,image/webp"})}

    def _validar_logo(self, campo):
        f = self.cleaned_data.get(campo)
        if f and hasattr(f, "image"):  # archivo recién subido (ImageField ya verificó que es imagen)
            if f.size > LOGO_MAX_BYTES:
                raise forms.ValidationError("El logo no puede pesar más de 2 MB.")
            if getattr(f.image, "format", None) not in LOGO_FORMATOS:
                raise forms.ValidationError("Usa una imagen PNG, JPG o WEBP.")
        return f

    def clean_logo_claro(self):
        return self._validar_logo("logo_claro")

    def clean_logo_oscuro(self):
        return self._validar_logo("logo_oscuro")

    def clean_color_primario(self):
        return self.cleaned_data["color_primario"].lower()

    def clean_color_acento(self):
        return self.cleaned_data["color_acento"].lower()


class ReglasForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Configuracion
        fields = ["umbral_inasistencias", "edad_minima", "edad_maxima", "max_talleres_por_participante",
                  "login_intentos_max", "login_bloqueo_minutos", "permitir_recuperar_clave"]

    def clean(self):
        d = super().clean()
        if d.get("edad_minima") is not None and d.get("edad_maxima") is not None and d["edad_minima"] > d["edad_maxima"]:
            self.add_error("edad_maxima", "Debe ser mayor o igual que la edad mínima.")
        return d


class AccesosForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Configuracion
        fields = ["google_login_activo", "google_dominio"]

    def clean_google_dominio(self):
        d = self.cleaned_data["google_dominio"].strip().lower().lstrip("@")
        if d and not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", d):
            raise forms.ValidationError("Escribe solo el dominio, por ejemplo: micentro.pe")
        return d


class CategoriaForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ["nombre", "color", "orden", "activa"]
        widgets = {"color": forms.TextInput(attrs={"type": "color"})}

    def clean_nombre(self):
        n = " ".join(self.cleaned_data["nombre"].split())
        if Categoria.objects.filter(nombre__iexact=n).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ya existe una categoría con ese nombre.")
        return n


class TipoSolicitudForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = TipoSolicitud
        fields = ["nombre", "requiere_taller", "libera_cupo", "orden", "activo"]

    def clean_nombre(self):
        n = " ".join(self.cleaned_data["nombre"].split())
        if TipoSolicitud.objects.filter(nombre__iexact=n).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ya existe un tipo con ese nombre.")
        return n


def _limpiar_username(valor: str) -> str:
    u = valor.strip().lower()
    if not re.fullmatch(r"[a-z0-9._]{3,20}", u):
        raise forms.ValidationError("3 a 20 caracteres: letras, números, punto o guion bajo.")
    return u


class _CorreoUnico:
    def clean_email(self):
        e = self.cleaned_data.get("email", "").strip().lower()
        pk = getattr(getattr(self, "usuario", None), "pk", None)
        if e and User.objects.filter(email__iexact=e).exclude(pk=pk).exists():
            raise forms.ValidationError("Otro usuario ya tiene ese correo.")
        return e


class UsuarioNuevoForm(_CorreoUnico, BootstrapMixin, forms.Form):
    username = forms.CharField(label="Usuario", max_length=20)
    first_name = forms.CharField(label="Nombres", max_length=150)
    last_name = forms.CharField(label="Apellidos", max_length=150, required=False)
    email = forms.EmailField(label="Correo", required=False,
                             help_text="Necesario para entrar con Google y recuperar la contraseña.")
    rol = forms.ChoiceField(choices=[(r, r) for r in ROLES])
    password = forms.CharField(label="Contraseña temporal", widget=forms.PasswordInput(
        attrs={"autocomplete": "new-password"}, render_value=True))

    def clean_username(self):
        u = _limpiar_username(self.cleaned_data["username"])
        if User.objects.filter(username__iexact=u).exists():
            raise forms.ValidationError("Ese usuario ya existe.")
        return u

    def clean(self):
        d = super().clean()
        if d.get("password"):
            try:
                validate_password(d["password"], User(username=d.get("username", ""),
                                                      first_name=d.get("first_name", ""), email=d.get("email", "")))
            except forms.ValidationError as e:
                self.add_error("password", e)
        return d


class UsuarioEditarForm(_CorreoUnico, BootstrapMixin, forms.Form):
    first_name = forms.CharField(label="Nombres", max_length=150)
    last_name = forms.CharField(label="Apellidos", max_length=150, required=False)
    email = forms.EmailField(label="Correo", required=False,
                             help_text="Necesario para entrar con Google y recuperar la contraseña.")
    rol = forms.ChoiceField(choices=[(r, r) for r in ROLES])

    def __init__(self, *a, usuario=None, **kw):
        self.usuario = usuario
        super().__init__(*a, **kw)
        if usuario is not None and usuario.is_superuser:
            self.fields["rol"].disabled = True
            self.fields["rol"].help_text = "El superusuario siempre es Administración."
