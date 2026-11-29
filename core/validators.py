from django.core.validators import RegexValidator

color_hex = RegexValidator(r"^#[0-9A-Fa-f]{6}$", "Usa un color en formato #RRGGBB.")
