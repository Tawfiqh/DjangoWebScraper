"""
Example management command template.
Admin can run this via: python manage.py example_command
"""
from django.core.management.base import BaseCommand
from documents.models import Document


class Command(BaseCommand):
    """
    Example management command.
    Replace this with your actual admin scripts/commands.
    """
    help = 'Example management command - replace with your actual command logic'

    def add_arguments(self, parser):
        """
        Add command-line arguments.
        """
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Run without making changes',
        )

    def handle(self, *args, **options):
        """
        Command execution logic.
        """
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('Dry run mode - no changes will be made'))
        
        # Example: Count public documents
        public_count = Document.objects.filter(is_public=True).count()
        self.stdout.write(
            self.style.SUCCESS(f'Found {public_count} public documents')
        )
        
        # Add your command logic here
        # Example operations:
        # - Bulk update documents
        # - Generate reports
        # - Clean up old files
        # - Import/export data
        # etc.
        
        if not dry_run:
            self.stdout.write(self.style.SUCCESS('Command completed successfully'))
        else:
            self.stdout.write(self.style.WARNING('Dry run completed - no changes made'))
