"""Política de inicio de sesión con Google (independiente de allauth para poder probarla).

Regla: Google nunca crea cuentas ni asigna roles. Solo permite entrar a usuarios que
Administración ya registró con ese correo, que estén activos y (si se configuró) cuyo
correo pertenezca al dominio permitido.
"""
from django.contrib.auth import get_user_model


def resolver_usuario_google(emails, existente, cfg):
    """
    emails: lista de (correo, verificado) que entregó Google.
    existente: usuario ya vinculado a esa cuenta de Google (o None).
    Devuelve (usuario, None) si se permite el acceso, o (None, mensaje_de_error).
    """
    if not cfg.google_login_activo:
        return None, "El inicio de sesión con Google está desactivado."
    verificados = [e.strip().lower() for e, ok in emails if e and ok]
    if not verificados:
        return None, "Google no confirmó tu correo. Usa tu usuario y contraseña."
    dominio = (cfg.google_dominio or "").strip().lower().lstrip("@")
    if dominio:
        verificados = [e for e in verificados if e.endswith("@" + dominio)]
        if not verificados:
            return None, f"Solo se permiten cuentas de Google del dominio @{dominio}."

    if existente is not None:
        if not existente.is_active:
            return None, "Tu cuenta está desactivada. Contacta a Administración."
        return existente, None

    User = get_user_model()
    for correo in verificados:
        candidatos = list(User.objects.filter(email__iexact=correo)[:2])
        if len(candidatos) > 1:
            return None, "Hay más de un usuario con ese correo. Pide a Administración que lo corrija."
        if candidatos:
            u = candidatos[0]
            if not u.is_active:
                return None, "Tu cuenta está desactivada. Contacta a Administración."
            return u, None
    return None, (f"El correo {verificados[0]} no está registrado. Pide a Administración que lo "
                  "agregue a tu usuario y vuelve a intentarlo.")
