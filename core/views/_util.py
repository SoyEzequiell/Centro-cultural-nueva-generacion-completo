from urllib.parse import urlencode

from django.urls import reverse


def url_con(nombre: str, *args, **params) -> str:
    """reverse() + querystring (ignora parámetros vacíos)."""
    q = {k: v for k, v in params.items() if v not in (None, "")}
    return reverse(nombre, args=args) + ("?" + urlencode(q) if q else "")
