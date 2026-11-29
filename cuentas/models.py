from django.db import models


class IntentoAcceso(models.Model):
    """Registro de intentos de login con usuario y contraseña (para bloqueo y auditoría)."""
    usuario = models.CharField(max_length=150)
    ip = models.GenericIPAddressField(null=True, blank=True)
    exitoso = models.BooleanField(default=False)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-fecha"]
        verbose_name = "intento de acceso"
        verbose_name_plural = "intentos de acceso"
        indexes = [models.Index(fields=["usuario", "ip", "fecha"], name="intento_usuario_ip_fecha")]

    def __str__(self):
        return f"{self.usuario} · {'ok' if self.exitoso else 'fallido'} · {self.fecha:%d/%m/%Y %H:%M}"
