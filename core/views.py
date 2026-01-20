"""
Views for core app.
"""
from django.shortcuts import render
from documents.models import Document


def landing_page(request):
    """
    Landing page view showing public documents preview.
    Accessible to all users (including anonymous).
    """
    # Get recent public documents for preview
    recent_documents = Document.objects.filter(is_public=True).order_by('-upload_datetime')[:6]
    
    context = {
        'recent_documents': recent_documents,
    }
    return render(request, 'core/landing.html', context)
