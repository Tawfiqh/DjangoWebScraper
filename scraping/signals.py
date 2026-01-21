"""
Signal handlers for scraping app.
"""
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import YouTubeScrapeConfig
from .scheduler import update_all_schedules


# After a YouTubeScrapeConfig is created or updated, schedule the scrape
@receiver(post_save, sender=YouTubeScrapeConfig)
def schedule_scrape_config_signal(sender, instance, created, **kwargs):
    """
    Automatically schedule scrape configs when they are created or updated.
    """
    if instance.is_active:
        update_all_schedules()


# After a YouTubeScrapeConfig config is deleted, remove the schedule
@receiver(post_delete, sender=YouTubeScrapeConfig)
def remove_scrape_config_schedule(sender, instance, **kwargs):
    """
    Remove schedules when scrape configs are deleted.
    """
    update_all_schedules()