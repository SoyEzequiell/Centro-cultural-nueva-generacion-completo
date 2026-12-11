from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from cuentas.roles import ROLES, rol_de

from .. import selectors


@login_required
def inicio(request):
    vistas = ROLES.get(rol_de(request.user), [])
    if not vistas:
        return render(request, "pages/cuentas/sin_rol.html", status=403)
    return render(request, "pages/panel/inicio.html", {"vista": "inicio", **selectors.panel(request.user, vistas)})
