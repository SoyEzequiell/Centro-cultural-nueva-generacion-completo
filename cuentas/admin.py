from django.contrib import admin

from .models import IntentoAcceso


@admin.register(IntentoAcceso)
class IntentoAccesoAdmin(admin.ModelAdmin):
    list_display = ["fecha", "usuario", "ip", "exitoso"]
    list_filter = ["exitoso"]
    search_fields = ["usuario", "ip"]
    readonly_fields = ["fecha", "usuario", "ip", "exitoso"]

    def has_add_permission(self, request):
        return False
