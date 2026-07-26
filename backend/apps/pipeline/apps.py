from django.apps import AppConfig


class PipelineConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.pipeline"
    verbose_name = "خط المعالجة"

    def ready(self):
        """Register all engine providers when Django starts."""
        from .provider_registration import register_all_providers
        register_all_providers()
