from django.contrib import admin

from .models import Asistencia, Categoria, Inscripcion, Participante, Solicitud, Taller, TipoSolicitud

admin.site.site_header = "Centro Cultural · Administración técnica"
admin.site.site_title = "Administración"
admin.site.index_title = "Datos del sistema (el cliente usa /gestion/)"


class NoDeleteModelAdmin(admin.ModelAdmin):
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ["nombre", "color", "orden", "activa"]
    list_editable = ["orden", "activa"]
    search_fields = ["nombre"]


@admin.register(TipoSolicitud)
class TipoSolicitudAdmin(admin.ModelAdmin):
    list_display = ["nombre", "requiere_taller", "libera_cupo", "orden", "activo"]
    list_editable = ["orden", "activo"]


@admin.register(Taller)
class TallerAdmin(NoDeleteModelAdmin):
    list_display = ["nombre", "categoria", "profesor", "docente", "horario", "capacidad", "inscritos", "estado"]
    list_filter = ["categoria", "estado"]
    search_fields = ["nombre", "profesor"]
    list_select_related = ["categoria", "docente"]

    def get_queryset(self, request):
        return super().get_queryset(request).con_conteo()

    @admin.display(description="inscritos", ordering="n_inscritos")
    def inscritos(self, obj):
        return obj.inscritos


@admin.register(Participante)
class ParticipanteAdmin(NoDeleteModelAdmin):
    list_display = ["nombres", "edad", "telefono", "correo", "activo"]
    list_filter = ["activo"]
    search_fields = ["nombres", "correo", "telefono"]
    readonly_fields = ["activo"]


@admin.register(Inscripcion)
class InscripcionAdmin(NoDeleteModelAdmin):
    list_display = ["participante", "taller", "fecha", "estado", "registrada_por", "cancelada_por"]
    list_filter = ["estado", "taller", "fecha"]
    search_fields = ["participante__nombres", "taller__nombre"]
    autocomplete_fields = ["participante"]
    list_select_related = ["participante", "taller", "registrada_por"]
    readonly_fields = ["estado", "cancelada_en", "cancelada_por"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Asistencia)
class AsistenciaAdmin(NoDeleteModelAdmin):
    list_display = ["fecha", "taller", "participante", "presente", "registrada_por"]
    list_filter = ["taller", "presente", "fecha"]
    search_fields = ["participante__nombres"]
    list_select_related = ["taller", "participante", "registrada_por"]


@admin.register(Solicitud)
class SolicitudAdmin(NoDeleteModelAdmin):
    list_display = ["fecha", "participante", "tipo", "taller", "atendida", "atendida_por"]
    list_filter = ["tipo", "atendida"]
    search_fields = ["participante__nombres", "detalle"]
    list_select_related = ["participante", "tipo", "taller", "atendida_por"]
