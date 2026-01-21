"""
Management command to manually trigger scrapes or update schedules.
"""
from django.core.management.base import BaseCommand
from django_q.tasks import async_task
from scraping.models import YouTubeScrapeConfig
from scraping.tasks import run_youtube_scrape
from scraping.scheduler import update_all_schedules

# Management command for manually running scraping operations
# TBC - these haven't been checked -- just AI generated
class Command(BaseCommand):
    """
    Management command for scraping operations.
    """
    help = 'Run scrapers or update schedules'

    def add_arguments(self, parser):
        """
        Add command-line arguments.
        """
        parser.add_argument(
            '--update-schedules',
            action='store_true',
            help='Update schedules for all active scrape configurations',
        )
        parser.add_argument(
            '--run-config',
            type=int,
            help='Run a specific scrape configuration by ID',
        )
        parser.add_argument(
            '--run-all-active',
            action='store_true',
            help='Run all active scrape configurations',
        )

    def handle(self, *args, **options):
        """
        Command execution logic.
        """
        if options['update_schedules']:
            self.stdout.write('Updating scrape schedules...')
            update_all_schedules()
            self.stdout.write(self.style.SUCCESS('Successfully updated all schedules'))
        
        elif options['run_config']:
            config_id = options['run_config']
            try:
                config = YouTubeScrapeConfig.objects.get(id=config_id)
                self.stdout.write(f'Running scrape config: {config.name}')
                async_task(run_youtube_scrape, config_id)
                self.stdout.write(self.style.SUCCESS(f'Queued scrape job for config {config_id}'))
            except YouTubeScrapeConfig.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'Scrape config {config_id} not found'))
        
        elif options['run_all_active']:
            active_configs = YouTubeScrapeConfig.objects.filter(is_active=True)
            count = 0
            for config in active_configs:
                async_task(run_youtube_scrape, config.id)
                count += 1
            self.stdout.write(self.style.SUCCESS(f'Queued {count} scrape job(s)'))
        
        else:
            self.stdout.write(self.style.WARNING('No action specified. Use --help for options.'))