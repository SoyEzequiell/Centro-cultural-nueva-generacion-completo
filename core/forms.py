import re

from django import forms
from django.contrib.auth import get_user_model

from cuentas.forms import BootstrapMixin
from cuentas.roles import PROFESOR
from gestion.conf import obtener_config

from .models import Categoria, Inscripcion, Participante, Solicitud, Taller, TipoSolicitud

User = get_user_model()


class TallerForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Taller
        fields = ["nombre", "categoria", "profesor", "horario", "capacidad", "estado", "imagen", "docente"]
        widgets = {"horario": forms.TextInput(attrs={"placeholder": "Lun y Mié 5:00 pm"})}

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        activas = Categoria.objects.filter(activa=True)
        cats = activas
        if self.instance.pk:  # conservar la categoría actual aunque se haya desactivado
            cats = Categoria.objects.filter(pk=self.instance.categoria_id) | activas
        self.fields["categoria"].queryset = cats.distinct()
        docente = self.fields["docente"]
        docente.queryset = User.objects.filter(groups__name=PROFESOR, is_active=True).distinct().order_by("first_name")
        docente.label_from_instance = lambda u: u.get_full_name() or u.username
        docente.empty_label = "— Sin asignar —"

    def clean_capacidad(self):
        c = self.cleaned_data["capacidad"]
        if c < 1:
            raise forms.ValidationError("Debe ser al menos 1.")
        if self.instance.pk and c < self.instance.inscritos:
            raise forms.ValidationError(f"Hay {self.instance.inscritos} inscritos; la capacidad no puede ser menor.")
        return c


class ParticipanteForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Participante
        fields = ["nombres", "edad", "telefono", "correo", "emergencia"]
        widgets = {"emergencia": forms.TextInput(attrs={"placeholder": "Nombre y teléfono"}),
                   "telefono": forms.TextInput(attrs={"inputmode": "tel"})}

    def clean_nombres(self):
        return " ".join(self.cleaned_data["nombres"].split())

    def clean_edad(self):
        e = self.cleaned_data["edad"]
        cfg = obtener_config()
        if not cfg.edad_minima <= e <= cfg.edad_maxima:
            raise forms.ValidationError(f"La edad debe estar entre {cfg.edad_minima} y {cfg.edad_maxima}.")
        return e

    def clean_telefono(self):
        t = self.cleaned_data["telefono"].strip()
        if not re.fullmatch(r"\+?[0-9 ()\-]{7,20}", t) or not 7 <= len(re.sub(r"\D", "", t)) <= 15:
            raise forms.ValidationError("Teléfono no válido (7 a 15 dígitos).")
        return t

    def clean_correo(self):
        c = self.cleaned_data["correo"].strip().lower()
        if Participante.objects.filter(correo__iexact=c).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ya hay un participante con ese correo.")
        return c


class SolicitudForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Solicitud
        fields = ["participante", "tipo", "taller", "detalle"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["participante"].queryset = Participante.objects.filter(activo=True)
        self.fields["participante"].widget.attrs["data-searchable-select"] = "Buscar participante…"
        self.fields["tipo"].queryset = TipoSolicitud.objects.filter(activo=True)
        self.fields["taller"].queryset = Taller.objects.select_related("categoria")
        self.fields["taller"].empty_label = "— Ninguno —"

    def clean(self):
        d = super().clean()
        tipo, taller, p = d.get("tipo"), d.get("taller"), d.get("participante")
        if tipo and (tipo.requiere_taller or tipo.libera_cupo) and not taller:
            self.add_error("taller", f"Para «{tipo}» indica el taller.")
        elif tipo and tipo.libera_cupo and taller and p and not taller.inscripciones.filter(
                participante=p, estado=Inscripcion.ACTIVA).exists():
            self.add_error("taller", "El participante no está inscrito en ese taller.")
        return d


class ReportesForm(BootstrapMixin, forms.Form):
    desde = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    hasta = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        data = super().clean()
        desde, hasta = data.get("desde"), data.get("hasta")
        if desde and hasta and desde > hasta:
            raise forms.ValidationError("La fecha inicial no puede ser posterior a la fecha final.")
        return data
