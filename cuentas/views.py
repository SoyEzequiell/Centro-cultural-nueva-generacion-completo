from django.conf import settings
from django.contrib import messages
from django.contrib.auth import views as auth
from django.contrib.auth.decorators import login_required
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST

from gestion.conf import obtener_config

from .forms import ClaveForm, NuevaClaveForm, RecuperarForm
from .roles import rol_de
from .seguridad import ip_cliente, minutos_bloqueo, registrar_intento


class Login(auth.LoginView):
    """Login de Django con bloqueo temporal tras intentos fallidos (configurable en /gestion/)."""
    template_name = "pages/cuentas/login.html"
    redirect_authenticated_user = True

    def post(self, request, *a, **kw):
        cfg = obtener_config(request)
        usuario = request.POST.get("username", "")
        minutos = minutos_bloqueo(usuario, ip_cliente(request), cfg)
        if minutos:
            # Formulario sin datos: no se llega a comprobar la contraseña.
            ctx = self.get_context_data(form=self.form_class(request=request), bloqueado=minutos, usuario=usuario)
            return self.render_to_response(ctx, status=429)
        return super().post(request, *a, **kw)

    def form_invalid(self, form):
        registrar_intento(self.request.POST.get("username", ""), ip_cliente(self.request), exitoso=False)
        return super().form_invalid(form)

    def form_valid(self, form):
        u = form.get_user()
        if not rol_de(u):
            form.add_error(None, "Usuario o contraseña incorrectos.")
            return self.form_invalid(form)
        registrar_intento(u.get_username(), ip_cliente(self.request), exitoso=True)
        messages.success(self.request, f"Bienvenido/a, {u.get_short_name() or u.get_username()}")
        return super().form_valid(form)


class MiCuenta(SuccessMessageMixin, auth.PasswordChangeView):
    """Mi cuenta: cambio de contraseña y vinculación con Google."""
    template_name = "pages/cuentas/mi_cuenta.html"
    form_class = ClaveForm
    success_url = reverse_lazy("mi_cuenta")
    success_message = "Contraseña actualizada"

    def get_context_data(self, **kw):
        ctx = super().get_context_data(**kw)
        u = self.request.user
        ctx["google_vinculado"] = (
            u.socialaccount_set.filter(provider="google").first() if hasattr(u, "socialaccount_set") else None)
        return ctx


@login_required
@require_POST
def desvincular_google(request):
    u = request.user
    if not hasattr(u, "socialaccount_set"):
        return redirect("mi_cuenta")
    if not u.has_usable_password():
        messages.error(request, "Primero define una contraseña; si no, no podrías volver a entrar.")
    else:
        u.socialaccount_set.filter(provider="google").delete()
        messages.success(request, "Cuenta de Google desvinculada")
    return redirect("mi_cuenta")


class _RecuperacionActiva:
    def dispatch(self, request, *a, **kw):
        if not obtener_config(request).permitir_recuperar_clave:
            return render(request, "pages/cuentas/recuperar_desactivado.html", status=403)
        return super().dispatch(request, *a, **kw)


class Recuperar(_RecuperacionActiva, auth.PasswordResetView):
    template_name = "pages/cuentas/recuperar.html"
    form_class = RecuperarForm
    email_template_name = "cuentas/email_recuperar.txt"
    subject_template_name = "cuentas/asunto_recuperar.txt"
    success_url = reverse_lazy("password_reset_done")
    from_email = settings.DEFAULT_FROM_EMAIL

    def form_valid(self, form):
        # Dominio del enlace: el host real de la petición (ya validado contra ALLOWED_HOSTS),
        # no el "example.com" por defecto del framework de sitios.
        self.domain_override = self.request.get_host()
        self.use_https = self.request.is_secure()
        self.extra_email_context = {"centro": obtener_config(self.request).nombre}
        return super().form_valid(form)


class RecuperarConfirmar(_RecuperacionActiva, auth.PasswordResetConfirmView):
    template_name = "pages/cuentas/recuperar_confirmar.html"
    form_class = NuevaClaveForm
    success_url = reverse_lazy("password_reset_complete")
