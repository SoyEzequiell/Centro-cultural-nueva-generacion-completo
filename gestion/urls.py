from django.urls import path

from . import views as v

urlpatterns = [
    path("", v.inicio, name="gestion"),
    path("marca/", v.marca, name="gestion_marca"),
    path("catalogos/", v.catalogos, name="gestion_catalogos"),
    path("catalogos/categoria/nueva/", v.categoria, name="gestion_categoria_nueva"),
    path("catalogos/categoria/<int:pk>/", v.categoria, name="gestion_categoria"),
    path("catalogos/tipo/nuevo/", v.tipo_solicitud, name="gestion_tipo_nuevo"),
    path("catalogos/tipo/<int:pk>/", v.tipo_solicitud, name="gestion_tipo"),
    path("catalogos/<str:cual>/<int:pk>/eliminar/", v.catalogo_eliminar, name="gestion_catalogo_eliminar"),
    path("reglas/", v.reglas, name="gestion_reglas"),
    path("usuarios/", v.usuarios, name="gestion_usuarios"),
    path("usuarios/<int:pk>/", v.usuario_editar, name="gestion_usuario"),
    path("usuarios/<int:pk>/activar/", v.usuario_activar, name="gestion_usuario_activar"),
    path("usuarios/<int:pk>/clave/", v.usuario_clave, name="gestion_usuario_clave"),
    path("usuarios/<int:pk>/desvincular/", v.usuario_desvincular, name="gestion_usuario_desvincular"),
    path("accesos/", v.accesos, name="gestion_accesos"),
]
