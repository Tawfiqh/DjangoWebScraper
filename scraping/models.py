"""
Scraping models for DjangoTemplate26 project.
"""
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator


class YouTubeScrapeConfig(models.Model):
    """
    Configuration for YouTube channel scraping jobs.
    """
    FREQUENCY_CHOICES = [
        ('0 * * * *', 'Hourly'),
        ('0 */6 * * *', 'Every 6 hours'),
        ('0 0 * * *', 'Daily'),
        ('0 0 * * 0', 'Weekly'),
        ('0 0 1 * *', 'Monthly'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    name = models.CharField(
        max_length=255,
        help_text='Human-readable name for this scrape configuration'
    )
    channel_url = models.URLField(
        help_text='YouTube channel URL (e.g., https://www.youtube.com/@channelname or https://www.youtube.com/channel/CHANNEL_ID)'
    )
    search_terms = models.TextField(
        help_text='Comma-separated search terms to filter videos (e.g., "python, django, tutorial")'
    )
    frequency = models.CharField(
        max_length=50,
        choices=FREQUENCY_CHOICES,
        default='0 0 * * *',
        help_text='How often to run this scrape (cron expression)'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Enable or disable this scrape configuration'
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='youtube_scrape_configs',
        help_text='User who created this configuration'
    )
    max_results_per_scrape = models.IntegerField(
        default=10,
        validators=[MinValueValidator(1)],
        help_text='Maximum number of videos to download per scrape run'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'YouTube Scrape Configuration'
        verbose_name_plural = 'YouTube Scrape Configurations'
    
    def __str__(self):
        return f"{self.name} ({self.channel_url})"
    
    def get_search_terms_list(self):
        """Return search terms as a list."""
        return [term.strip() for term in self.search_terms.split(',') if term.strip()]


class ScrapeRun(models.Model):
    """
    Tracks individual scrape execution runs.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('running', 'Running'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    scrape_config = models.ForeignKey(
        YouTubeScrapeConfig,
        on_delete=models.CASCADE,
        related_name='scrape_runs',
        help_text='The scrape configuration that was executed'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    videos_found = models.IntegerField(default=0, help_text='Number of videos found matching search criteria')
    documents_created = models.IntegerField(default=0, help_text='Number of documents successfully created')
    error_message = models.TextField(blank=True, help_text='Error message if scrape failed')
    documents = models.ManyToManyField(
        'documents.Document',
        related_name='scrape_runs',
        blank=True,
        help_text='Documents created by this scrape run'
    )
    
    class Meta:
        ordering = ['-started_at']
        verbose_name = 'Scrape Run'
        verbose_name_plural = 'Scrape Runs'
    
    def __str__(self):
        return f"{self.scrape_config.name} - {self.status} ({self.started_at})"