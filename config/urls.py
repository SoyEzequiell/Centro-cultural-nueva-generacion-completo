from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("cuentas.urls")),
    path("gestion/", include("gestion.urls")),
    path("", include("core.urls")),
    # Logos subidos desde /gestion/ (archivos pequeños; para mucho tráfico, servir media desde Nginx/CDN)
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]
