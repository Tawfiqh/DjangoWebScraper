"""
Document models for DjangoTemplate26 project.
"""
from django.db import models
from django.conf import settings
from django.urls import reverse


class Tag(models.Model):
    """
    Tag model for categorizing documents.
    """
    name = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
        verbose_name = 'Tag'
        verbose_name_plural = 'Tags'
    
    def __str__(self):
        return self.name


class Document(models.Model):
    """
    Document model with flexible metadata fields.
    Can be extended for specific use cases (uni-notes, media files, etc.)
    """
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='documents'
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, help_text='Optional description of the document')
    
    # File upload
    file = models.FileField(upload_to='documents/%Y/%m/%d/')
    
    # Metadata fields - flexible for different use cases
    subject = models.CharField(max_length=100, blank=True, help_text='Subject, category, or media type')
    lecture_date = models.DateField(null=True, blank=True, help_text='Date associated with the document (e.g., lecture date)')
    tags = models.ManyToManyField(Tag, blank=True, related_name='documents')
    
    # Visibility
    is_public = models.BooleanField(
        default=False,
        help_text='If checked, this document will be visible to all users (including anonymous)'
    )
    
    # Timestamps
    upload_datetime = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-upload_datetime']
        verbose_name = 'Document'
        verbose_name_plural = 'Documents'
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('document-detail', kwargs={'pk': self.pk})
    
    def can_view(self, user):
        """
        Check if a user can view this document.
        Returns True if document is public or user is the owner or user is staff.
        """
        if self.is_public:
            return True
        if user.is_authenticated:
            if user == self.owner or user.is_staff:
                return True
        return False
    
    def can_edit(self, user):
        """
        Check if a user can edit this document.
        Returns True if user is the owner or user is staff.
        """
        if user.is_authenticated:
            return user == self.owner or user.is_staff
        return False
