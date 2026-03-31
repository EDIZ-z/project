from django.apps import AppConfig


class EdizzConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "edizz"
    label = "core"  # keep DB tables & migration app label unchanged
    verbose_name = "EDIZz"

    def ready(self) -> None:
        import edizz.signals  # noqa: F401
