"""Adaptadores de django-allauth: sin registro público y con la política de cuentas/google.py."""
from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse

try:  # allauth >= 0.58
    from allauth.core.exceptions import ImmediateHttpResponse
except ImportError:  # pragma: no cover
    from allauth.exceptions import ImmediateHttpResponse

from gestion.conf import obtener_config

from .google import resolver_usuario_google


class CuentaAdapter(DefaultAccountAdapter):
    def is_open_for_signup(self, request):
        return False


class GoogleAdapter(DefaultSocialAccountAdapter):
    def is_open_for_signup(self, request, sociallogin):
        return False

    @staticmethod
    def _correos(sociallogin):
        correos = [(e.email, bool(e.verified)) for e in sociallogin.email_addresses]
        if not correos:
            d = sociallogin.account.extra_data or {}
            if d.get("email"):
                correos = [(d["email"], bool(d.get("email_verified") or d.get("verified_email")))]
        return correos

    def pre_social_login(self, request, sociallogin):
        cfg = obtener_config(request)
        conectar = sociallogin.state.get("process") == "connect"
        if conectar:
            existente = request.user          # vincular Google a la cuenta con sesión iniciada
        else:
            existente = sociallogin.user if sociallogin.is_existing else None
        usuario, error = resolver_usuario_google(self._correos(sociallogin), existente, cfg)
        if error:
            messages.error(request, error)
            raise ImmediateHttpResponse(redirect("mi_cuenta" if conectar else "login"))
        if not conectar and not sociallogin.is_existing:
            sociallogin.connect(request, usuario)  # primera vez: se vincula a su usuario

    def get_connect_redirect_url(self, request, socialaccount):
        return reverse("mi_cuenta")
