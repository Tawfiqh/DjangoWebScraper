# Generated migration for scraping app

import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('documents', '0002_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='YouTubeScrapeConfig',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(help_text='Human-readable name for this scrape configuration', max_length=255)),
                ('channel_url', models.URLField(help_text='YouTube channel URL (e.g., https://www.youtube.com/@channelname or https://www.youtube.com/channel/CHANNEL_ID)')),
                ('search_terms', models.TextField(help_text='Comma-separated search terms to filter videos (e.g., "python, django, tutorial")')),
                ('frequency', models.CharField(choices=[('0 * * * *', 'Hourly'), ('0 */6 * * *', 'Every 6 hours'), ('0 0 * * *', 'Daily'), ('0 0 * * 0', 'Weekly'), ('0 0 1 * *', 'Monthly')], default='0 0 * * *', help_text='How often to run this scrape (cron expression)', max_length=50)),
                ('is_active', models.BooleanField(default=True, help_text='Enable or disable this scrape configuration')),
                ('max_results_per_scrape', models.IntegerField(default=10, help_text='Maximum number of videos to download per scrape run', validators=[django.core.validators.MinValueValidator(1)])),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('owner', models.ForeignKey(help_text='User who created this configuration', on_delete=django.db.models.deletion.CASCADE, related_name='youtube_scrape_configs', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'YouTube Scrape Configuration',
                'verbose_name_plural': 'YouTube Scrape Configurations',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='ScrapeRun',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('status', models.CharField(choices=[('pending', 'Pending'), ('running', 'Running'), ('completed', 'Completed'), ('failed', 'Failed')], default='pending', max_length=20)),
                ('started_at', models.DateTimeField(auto_now_add=True)),
                ('completed_at', models.DateTimeField(blank=True, null=True)),
                ('videos_found', models.IntegerField(default=0, help_text='Number of videos found matching search criteria')),
                ('documents_created', models.IntegerField(default=0, help_text='Number of documents successfully created')),
                ('error_message', models.TextField(blank=True, help_text='Error message if scrape failed')),
                ('scrape_config', models.ForeignKey(help_text='The scrape configuration that was executed', on_delete=django.db.models.deletion.CASCADE, related_name='scrape_runs', to='scraping.youtubescrapeconfig')),
            ],
            options={
                'verbose_name': 'Scrape Run',
                'verbose_name_plural': 'Scrape Runs',
                'ordering': ['-started_at'],
            },
        ),
        migrations.AddField(
            model_name='scraperun',
            name='documents',
            field=models.ManyToManyField(blank=True, help_text='Documents created by this scrape run', related_name='scrape_runs', to='documents.document'),
        ),
    ]