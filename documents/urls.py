"""
URL configuration for documents app.
"""
from django.urls import path
from .views import (
    PublicDocumentListView,
    MyDocumentsListView,
    DocumentDetailView,
    DocumentCreateView,
    DocumentUpdateView,
    DocumentDeleteView,
)

urlpatterns = [
    path('', PublicDocumentListView.as_view(), name='document-list'),
    path('my/', MyDocumentsListView.as_view(), name='my-documents'),
    path('<int:pk>/', DocumentDetailView.as_view(), name='document-detail'),
    path('upload/', DocumentCreateView.as_view(), name='document-upload'),
    path('<int:pk>/edit/', DocumentUpdateView.as_view(), name='document-edit'),
    path('<int:pk>/delete/', DocumentDeleteView.as_view(), name='document-delete'),
]
