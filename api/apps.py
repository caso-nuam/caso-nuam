from django.apps import AppConfig


class ApiConfig(AppConfig):
    """API JSON para la app Android (NUAM-66). Solo lectura en esta etapa."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "api"
    verbose_name = "API para la app móvil"
