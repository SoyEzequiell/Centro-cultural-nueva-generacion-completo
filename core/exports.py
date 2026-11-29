"""Exportación CSV segura (Excel), con protección contra inyección de fórmulas."""
import csv
from datetime import date, datetime

from django.http import HttpResponse

PREFIJOS_PELIGROSOS = ("=", "+", "-", "@", "\t", "\r", "\n")


def celda_segura(valor):
    """Neutraliza celdas que Excel/LibreOffice interpretarían como fórmula.

    Los números se dejan tal cual; cualquier texto que empiece por = + - @ o un
    carácter de control se precede con un apóstrofo.
    """
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "Sí" if valor else "No"
    if isinstance(valor, (int, float)):
        return valor
    if isinstance(valor, datetime):
        return valor.strftime("%d/%m/%Y %H:%M")
    if isinstance(valor, date):
        return valor.strftime("%d/%m/%Y")
    texto = str(valor)
    return "'" + texto if texto.startswith(PREFIJOS_PELIGROSOS) else texto


def respuesta_csv(nombre_archivo: str, cabecera, filas) -> HttpResponse:
    r = HttpResponse(content_type="text/csv; charset=utf-8")
    r["Content-Disposition"] = f'attachment; filename="{nombre_archivo}"'
    r["X-Content-Type-Options"] = "nosniff"
    r.write("﻿")  # BOM: Excel detecta UTF-8 y muestra bien las tildes
    w = csv.writer(r)
    w.writerow([celda_segura(c) for c in cabecera])
    for fila in filas:
        w.writerow([celda_segura(c) for c in fila])
    return r
