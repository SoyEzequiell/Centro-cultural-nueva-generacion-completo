from django.contrib.auth import get_user_model
from django.db.models import Prefetch
from django.shortcuts import render

from cuentas.roles import PROFESOR, vista_permitida

from ..models import Taller

User = get_user_model()


@vista_permitida("profesores")
def lista(request):
    talleres = Taller.objects.select_related("categoria").order_by("nombre")
    profesores = (User.objects.filter(groups__name=PROFESOR, is_active=True).distinct()
                  .order_by("first_name", "last_name", "username")
                  .prefetch_related(Prefetch("talleres_a_cargo", queryset=talleres)))
    return render(request, "pages/profesores/lista.html", {"vista": "profesores", "profesores": profesores})
