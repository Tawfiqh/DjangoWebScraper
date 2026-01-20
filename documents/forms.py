"""
Forms for documents app.
"""
from django import forms
from .models import Document, Tag


class DocumentForm(forms.ModelForm):
    """
    Form for creating and editing documents.
    """
    class Meta:
        model = Document
        fields = ['title', 'description', 'file', 'subject', 'lecture_date', 'tags', 'is_public']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'subject': forms.TextInput(attrs={'class': 'form-control'}),
            'lecture_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'tags': forms.SelectMultiple(attrs={'class': 'form-control'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        help_texts = {
            'is_public': 'If checked, this document will be visible to all users (including anonymous)',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tags'].queryset = Tag.objects.all().order_by('name')
