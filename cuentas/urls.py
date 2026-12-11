from django.conf import settings
from django.contrib.auth import views as auth
from django.urls import include, path
from django.views.generic import RedirectView

from . import views as v

urlpatterns = [
    path("login/", v.Login.as_view(), name="login"),
    path("salir/", auth.LogoutView.as_view(), name="logout"),
    path("mi-cuenta/", v.MiCuenta.as_view(), name="mi_cuenta"),
    path("mi-cuenta/desvincular-google/", v.desvincular_google, name="desvincular_google"),
    path("clave/", RedirectView.as_view(pattern_name="mi_cuenta"), name="cambiar_clave"),
    path("recuperar/", v.Recuperar.as_view(), name="password_reset"),
    path("recuperar/enviado/", auth.PasswordResetDoneView.as_view(
        template_name="pages/cuentas/recuperar_enviado.html"), name="password_reset_done"),
    path("recuperar/<uidb64>/<token>/", v.RecuperarConfirmar.as_view(), name="password_reset_confirm"),
    path("recuperar/listo/", auth.PasswordResetCompleteView.as_view(
        template_name="pages/cuentas/recuperar_listo.html"), name="password_reset_complete"),
]

if settings.ALLAUTH_INSTALADO:
    # Las pantallas propias de allauth (login, registro, recuperar) se redirigen a las nuestras;
    # de allauth solo se usan las rutas de Google (/cuentas/google/login/ y su callback).
    urlpatterns += [
        path("cuentas/login/", RedirectView.as_view(pattern_name="login")),
        path("cuentas/signup/", RedirectView.as_view(pattern_name="login")),
        path("cuentas/password/reset/", RedirectView.as_view(pattern_name="password_reset")),
        path("cuentas/3rdparty/", RedirectView.as_view(pattern_name="mi_cuenta")),
        path("cuentas/", include("allauth.urls")),
    ]
