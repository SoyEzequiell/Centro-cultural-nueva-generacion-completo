"""Reglas de negocio que modifican datos. Las vistas solo llaman a estas funciones."""


class ReglaNegocio(Exception):
    """Operación no permitida por una regla del centro. El mensaje se muestra al usuario."""
