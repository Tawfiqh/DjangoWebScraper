"""
Admin configuration for scraping app.
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import YouTubeScrapeConfig, ScrapeRun


class ScrapeRunInline(admin.TabularInline):
    """Inline display of scrape runs for a scrape config."""
    model = ScrapeRun
    extra = 0
    readonly_fields = ['status', 'started_at', 'completed_at', 'videos_found', 'documents_created', 'view_documents_link']
    can_delete = False
    fields = ['status', 'started_at', 'videos_found', 'documents_created', 'view_documents_link']
    
    def view_documents_link(self, obj):
        if obj.pk and obj.documents.exists():
            url = reverse('admin:scraping_scraperun_change', args=[obj.pk])
            return format_html('<a href="{}">View {} documents</a>', url, obj.documents.count())
        return '-'
    view_documents_link.short_description = 'Documents'
    
    def has_add_permission(self, request, obj=None):
        return False

# -=-=-=-=-=-= Admin interface for YouTubeScrapeConfig -=-=-=-=-=-= 
@admin.register(YouTubeScrapeConfig)
class YouTubeScrapeConfigAdmin(admin.ModelAdmin):
    """
    Admin interface for YouTubeScrapeConfig model.
    """
    # -=-=-=-=-=-= LIST PAGE -=-=-=-=-=-= 
    # Display fields on the main LIST page of YouTubeScrapeConfig in the admin interface
    list_display = ['name', 'channel_url', 'search_terms_preview', 'frequency', 'is_active', 'owner', 'created_at']
    list_filter = ['is_active', 'frequency', 'created_at', 'owner']
    search_fields = ['name', 'channel_url', 'search_terms', 'owner__username']
    readonly_fields = ['created_at', 'updated_at']
    filter_horizontal = []
    date_hierarchy = 'created_at'
    
    # -=-=-=-=-=-= DETAIL PAGE -=-=-=-=-=-= 
    # Display fields on the DETAIL page of YouTubeScrapeConfig in the admin interface
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'owner', 'channel_url', 'search_terms')
        }),
        ('Scraping Settings', {
            'fields': ('frequency', 'max_results_per_scrape', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    inlines = [ScrapeRunInline]
    
    actions = ['run_scrape_now']
    
    def search_terms_preview(self, obj):
        """Show truncated search terms."""
        terms = obj.search_terms[:50]
        return terms + '...' if len(obj.search_terms) > 50 else terms
    search_terms_preview.short_description = 'Search Terms'
    
    def save_model(self, request, obj, form, change):
        """Override save to update schedules."""
        super().save_model(request, obj, form, change)
        # Schedule will be updated via signal handler
    
    def run_scrape_now(self, request, queryset):
        """Admin action to manually trigger a scrape."""
        from .tasks import run_youtube_scrape
        from django_q.tasks import async_task
        
        count = 0
        for config in queryset:
            if config.is_active:
                async_task(run_youtube_scrape, config.id)
                count += 1
        
        self.message_user(
            request,
            f'Successfully queued {count} scrape job(s) for execution.'
        )
    run_scrape_now.short_description = 'Run scrape now (for selected configs)'


# -=-=-=-=-=-= Admin interface for ScrapeRuns -=-=-=-=-=-= 
@admin.register(ScrapeRun)
class ScrapeRunAdmin(admin.ModelAdmin):
    """
    Admin interface for ScrapeRun model.
    """
    # -=-=-=-=-=-= LIST PAGE -=-=-=-=-=-= 
    # Display fields on the main LIST page of ScrapeRuns in the admin interface
    list_display = ['scrape_config', 'status', 'started_at', 'completed_at', 'videos_found', 'documents_created', 'view_documents']
    list_filter = ['status', 'started_at', 'scrape_config']
    search_fields = ['scrape_config__name', 'scrape_config__channel_url', 'error_message']
    readonly_fields = [
        'scrape_config', 'status', 'started_at', 'completed_at',
        'videos_found', 'documents_created', 'error_message', 'documents_list'
    ]
    date_hierarchy = 'started_at'
    
    # -=-=-=-=-=-= DETAIL PAGE -=-=-=-=-=-= 
    # Display fields on the DETAIL page of ScrapeRuns in the admin interface
    fieldsets = (
        ('Run Information', {
            'fields': ('scrape_config', 'status', 'started_at', 'completed_at')
        }),
        ('Results', {
            'fields': ('videos_found', 'documents_created', 'documents_list')
        }),
        ('Error Information', {
            'fields': ('error_message',),
            'classes': ('collapse',)
        }),
    )
    
    # -=-=-=-=-=-= Helper used on the list page -=-=-=-=-=-= 
    def view_documents(self, obj):
        """Link to view created documents."""
        count = obj.documents.count()
        if count > 0:
            url = reverse('admin:documents_document_changelist')
            return format_html('<a href="{}?scrape_runs__id__exact={}">View {} documents</a>', url, obj.id, count)
        return 'No documents'
    view_documents.short_description = 'Documents'
    
    # -=-=-=-=-=-= Helper used on the details page -=-=-=-=-=-= 
    def documents_list(self, obj):
        """Display list of created documents."""
        documents = obj.documents.all()
        if documents.exists():
            links = []
            for doc in documents:
                url = reverse('admin:documents_document_change', args=[doc.pk])
                links.append(format_html('<a href="{}">{}</a>', url, doc.title))
            return format_html('<br>'.join(links))
        return 'No documents created'
    documents_list.short_description = 'Created Documents'
    
    def has_add_permission(self, request):
        """Disable manual creation of scrape runs."""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Allow deletion of scrape runs."""
        return True