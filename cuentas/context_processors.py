from .roles import rol_de, vistas_de


def menu(request):
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        return {"menu": vistas_de(user), "rol": rol_de(user)}
    return {}
