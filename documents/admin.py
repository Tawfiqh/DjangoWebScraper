"""
Admin configuration for documents app.
"""
from django.contrib import admin
from .models import Document, Tag


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    """
    Admin interface for Tag model.
    """
    list_display = ['name', 'created_at']
    search_fields = ['name']
    ordering = ['name']


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    """
    Admin interface for Document model.
    """
    list_display = ['title', 'owner', 'subject', 'is_public', 'upload_datetime']
    list_filter = ['is_public', 'upload_datetime', 'subject']
    search_fields = ['title', 'description', 'subject', 'owner__username']
    readonly_fields = ['upload_datetime', 'updated_at']
    filter_horizontal = ['tags']
    date_hierarchy = 'upload_datetime'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'description', 'owner', 'file')
        }),
        ('Metadata', {
            'fields': ('subject', 'lecture_date', 'tags')
        }),
        ('Visibility', {
            'fields': ('is_public',)
        }),
        ('Timestamps', {
            'fields': ('upload_datetime', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
