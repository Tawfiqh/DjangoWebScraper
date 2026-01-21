from django.apps import AppConfig


class ScrapingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'scraping'
    
    def ready(self):
        """Import signal handlers when app is ready."""
        import scraping.signals  # noqa