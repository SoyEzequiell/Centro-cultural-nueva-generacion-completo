"""Configuración interna, no asignada a los roles operativos del Caso 06."""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core.models import Categoria, TipoSolicitud
from core.services import ReglaNegocio
from cuentas.models import IntentoAcceso
from cuentas.roles import rol_de, vista_permitida

from . import services
from .models import Configuracion
from .forms import (AccesosForm, CategoriaForm, MarcaForm, ReglasForm, TipoSolicitudForm, UsuarioEditarForm,
                    UsuarioNuevoForm)

User = get_user_model()
gestion = vista_permitida("gestion")


def _ctx(seccion, **kw):
    return {"vista": "gestion", "seccion": seccion, **kw}


def _guardar_config(request, form_class, seccion, plantilla, mensaje, **extra):
    # Instancia propia para el formulario: si los datos son inválidos no deben "contaminar"
    # la configuración que usa el resto de la página (colores, logos).
    form = form_class(request.POST or None, request.FILES or None, instance=Configuracion.actual())
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.actualizado_por = request.user
        obj.save()
        messages.success(request, mensaje)
        return redirect(f"gestion_{seccion}")
    return render(request, plantilla, _ctx(seccion, form=form, **extra))


@gestion
def inicio(request):
    return redirect("gestion_marca")


@gestion
def marca(request):
    return _guardar_config(request, MarcaForm, "marca", "pages/gestion/marca.html", "Identidad visual actualizada")


@gestion
def reglas(request):
    return _guardar_config(request, ReglasForm, "reglas", "pages/gestion/reglas.html", "Reglas actualizadas")


@gestion
def accesos(request):
    vinculadas = []
    if settings.ALLAUTH_INSTALADO:
        from allauth.socialaccount.models import SocialAccount
        vinculadas = SocialAccount.objects.filter(provider="google").select_related("user")
    return _guardar_config(
        request, AccesosForm, "accesos", "pages/gestion/accesos.html", "Políticas de acceso actualizadas",
        vinculadas=vinculadas, google_configurado=settings.GOOGLE_HABILITADO, allauth=settings.ALLAUTH_INSTALADO,
        fallidos=IntentoAcceso.objects.filter(exitoso=False)[:20],
        callback=request.build_absolute_uri("/cuentas/google/login/callback/"))


# ------------------------------------------------------------------ catálogos
@gestion
def catalogos(request):
    return render(request, "pages/gestion/catalogos.html", _ctx(
        "catalogos", categorias=Categoria.objects.all(), tipos=TipoSolicitud.objects.all(),
        form_cat=CategoriaForm(prefix="cat"), form_tipo=TipoSolicitudForm(prefix="tipo")))


def _editar_catalogo(request, modelo, form_class, prefijo, pk, etiqueta):
    obj = get_object_or_404(modelo, pk=pk) if pk else None
    form = form_class(request.POST or None, instance=obj, prefix=prefijo)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"{etiqueta} guardada")
        return redirect("gestion_catalogos")
    if request.method == "POST" and not obj:  # alta desde la pantalla de catálogos con errores
        messages.error(request, "Revisa los datos: " + "; ".join(e for errs in form.errors.values() for e in errs))
        return redirect("gestion_catalogos")
    return render(request, "pages/compartidas/form.html", _ctx(
        "catalogos", form=form, titulo=f"Editar {etiqueta.lower()}", volver=reverse("gestion_catalogos")))


@gestion
def categoria(request, pk=None):
    return _editar_catalogo(request, Categoria, CategoriaForm, "cat", pk, "Categoría")


@gestion
def tipo_solicitud(request, pk=None):
    return _editar_catalogo(request, TipoSolicitud, TipoSolicitudForm, "tipo", pk, "Tipo de solicitud")


@gestion
@require_POST
def catalogo_eliminar(request, cual, pk):
    modelo = {"categoria": Categoria, "tipo": TipoSolicitud}.get(cual)
    if modelo is None:
        return redirect("gestion_catalogos")
    obj = get_object_or_404(modelo, pk=pk)
    try:
        obj.delete()
        messages.success(request, f"«{obj}» eliminado")
    except ProtectedError:
        messages.error(request, f"«{obj}» está en uso. Desactívalo en lugar de eliminarlo para conservar el historial.")
    return redirect("gestion_catalogos")


# ------------------------------------------------------------------ usuarios
@gestion
def usuarios(request):
    form = UsuarioNuevoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        u = services.crear_usuario(form.cleaned_data)
        messages.success(request, f"Usuario {u.username} creado")
        return redirect("gestion_usuarios")
    lista = User.objects.order_by("username").prefetch_related("groups")
    google_ids = set()
    if settings.ALLAUTH_INSTALADO:
        from allauth.socialaccount.models import SocialAccount
        google_ids = set(SocialAccount.objects.filter(provider="google").values_list("user_id", flat=True))
    return render(request, "pages/gestion/usuarios.html", _ctx(
        "usuarios", form=form, lista=[(u, rol_de(u), u.pk in google_ids) for u in lista]))


@gestion
def usuario_editar(request, pk):
    u = get_object_or_404(User, pk=pk)
    inicial = {"first_name": u.first_name, "last_name": u.last_name, "email": u.email, "rol": rol_de(u)}
    form = UsuarioEditarForm(request.POST or None, initial=inicial, usuario=u)
    if request.method == "POST" and form.is_valid():
        try:
            services.actualizar_usuario(u, form.cleaned_data, request.user)
        except ReglaNegocio as e:
            messages.error(request, str(e))
        else:
            messages.success(request, f"Usuario {u.username} actualizado")
            return redirect("gestion_usuarios")
    return render(request, "pages/compartidas/form.html", _ctx(
        "usuarios", form=form, titulo=f"Editar usuario · {u.username}", volver=reverse("gestion_usuarios")))


@gestion
@require_POST
def usuario_activar(request, pk):
    u = get_object_or_404(User, pk=pk)
    try:
        activo = services.alternar_activo(u, request.user)
    except ReglaNegocio as e:
        messages.error(request, str(e))
    else:
        messages.success(request, f"{u.username} {'activado' if activo else 'desactivado'}")
    return redirect("gestion_usuarios")


@gestion
@require_POST
def usuario_clave(request, pk):
    u = get_object_or_404(User, pk=pk)
    try:
        services.restablecer_clave(u, request.POST.get("password", ""))
    except ReglaNegocio as e:
        messages.error(request, str(e))
    else:
        messages.success(request, f"Contraseña de {u.username} restablecida. Comunícasela por un medio seguro.")
    return redirect("gestion_usuarios")


@gestion
@require_POST
def usuario_desvincular(request, pk):
    u = get_object_or_404(User, pk=pk)
    n = services.desvincular_google(u)
    messages.success(request, f"Google desvinculado de {u.username}" if n else "No tenía Google vinculado")
    return redirect("gestion_usuarios")
