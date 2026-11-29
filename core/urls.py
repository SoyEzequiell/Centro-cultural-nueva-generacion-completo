from django.urls import path

from .views import asistencia, atencion, inscripciones, panel, participantes, reportes, talleres

urlpatterns = [
    path("", panel.inicio, name="inicio"),

    path("talleres/", talleres.lista, name="talleres"),
    path("talleres/nuevo/", talleres.formulario, name="taller_nuevo"),
    path("talleres/<int:pk>/editar/", talleres.formulario, name="taller_editar"),
    path("talleres/<int:pk>/eliminar/", talleres.eliminar, name="taller_eliminar"),

    path("participantes/", participantes.lista, name="participantes"),
    path("participantes/<int:pk>/", participantes.historial, name="participante_historial"),
    path("participantes/<int:pk>/editar/", participantes.editar, name="participante_editar"),
    path("participantes/<int:pk>/estado/", participantes.cambiar_estado, name="participante_estado"),
    path("participantes/<int:pk>/eliminar/", participantes.eliminar, name="participante_eliminar"),

    path("inscripciones/", inscripciones.vista, name="inscripciones"),
    path("inscripciones/inscribir/", inscripciones.inscribir, name="inscribir"),
    path("inscripciones/<int:pk>/retirar/", inscripciones.retirar, name="retirar_inscripcion"),

    path("asistencia/", asistencia.vista, name="asistencia"),
    path("atencion/", atencion.vista, name="atencion"),
    path("atencion/<int:pk>/atender/", atencion.atender, name="atender"),
    path("reportes/", reportes.vista, name="reportes"),
]
