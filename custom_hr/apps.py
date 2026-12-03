from django.apps import AppConfig


class CustomHrConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "custom_hr"
    verbose_name = "Custom HR Extensions"
