from django.apps import AppConfig


class ModulopeliculasConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'moduloPeliculas'

    def ready(self):
        from . import signals  # noqa: F401  (registra los signals de Guardian)
