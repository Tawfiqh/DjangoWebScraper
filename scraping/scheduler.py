"""
Scheduling logic for automated scraping.
"""
from django_q.tasks import schedule
from django.utils import timezone
from .models import YouTubeScrapeConfig


# Helper that is used to schedule a scrape configuration to run based on its frequency
def schedule_scrape_config(scrape_config):
    """
    Schedule a scrape configuration to run based on its frequency.
    
    Args:
        scrape_config: YouTubeScrapeConfig instance
    """
    # Schedule the task with cron expression
    # Include config ID in name for easy identification
    schedule(
        'scraping.tasks.run_youtube_scrape',
        scrape_config.id,
        schedule_type='C',
        cron=scrape_config.frequency,
        name=f"YouTube Scrape: [{scrape_config.id}] {scrape_config.name}",
        repeats=-1,  # Repeat indefinitely
    )

# Helper that is used after a YouTubeScrapeConfig config is created or updated
# to update the schedules for all active scrape configs
def update_all_schedules():
    """
    Update schedules for all active scrape configurations.
    Only adds schedules that don't exist and removes schedules for inactive/deleted configs.
    This should be called when configs are created or updated.
    """
    import re
    from django_q.models import Schedule
    
    # Get all active scrape configs
    active_configs = YouTubeScrapeConfig.objects.filter(is_active=True)
    active_config_ids = set(active_configs.values_list('id', flat=True))
    
    # Get all existing schedules for scrape configs
    existing_schedules = Schedule.objects.filter(name__startswith='YouTube Scrape:')
    
    # Track which configs already have schedules
    scheduled_config_ids = set()
    
    for schedule_obj in existing_schedules:
        # Extract config ID from schedule name (format: "YouTube Scrape: [ID] Name")
        match = re.search(r'\[(\d+)\]', schedule_obj.name)
        if match:
            config_id = int(match.group(1))
            if config_id in active_config_ids:
                # Schedule exists for an active config
                scheduled_config_ids.add(config_id)
                # Check if frequency has changed and update if needed
                config = YouTubeScrapeConfig.objects.get(id=config_id)
                if schedule_obj.cron != config.frequency:
                    # Frequency changed, delete old schedule and create new one
                    schedule_obj.delete()
                    scheduled_config_ids.discard(config_id)
            else:
                # Config is inactive or deleted, remove the schedule
                schedule_obj.delete()
        else:
            # Old format without ID, try to match by checking func_args
            try:
                if schedule_obj.func_args:
                    config_id = schedule_obj.func_args[0]
                    if config_id in active_config_ids:
                        scheduled_config_ids.add(config_id)
                    else:
                        schedule_obj.delete()
                else:
                    # Can't determine config, remove orphaned schedule
                    schedule_obj.delete()
            except (IndexError, AttributeError, TypeError):
                # Can't parse, remove orphaned schedule
                schedule_obj.delete()
    
    # Add schedules for configs that don't have one yet
    for config in active_configs:
        if config.id not in scheduled_config_ids:
            schedule_scrape_config(config)