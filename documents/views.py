"""
Views for documents app.
"""
from django.shortcuts import get_object_or_404, redirect
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.db.models import Q
from .models import Document
from .forms import DocumentForm


class PublicDocumentListView(ListView):
    """
    List view showing all public documents.
    Accessible to all users (including anonymous).
    """
    model = Document
    template_name = 'documents/list.html'
    context_object_name = 'documents'
    paginate_by = 20
    
    def get_queryset(self):
        """
        Return only public documents, ordered by most recent.
        """
        return Document.objects.filter(is_public=True).order_by('-upload_datetime')


class MyDocumentsListView(LoginRequiredMixin, ListView):
    """
    List view showing the logged-in user's own documents.
    Requires authentication.
    """
    model = Document
    template_name = 'documents/my_list.html'
    context_object_name = 'documents'
    paginate_by = 20
    
    def get_queryset(self):
        """
        Return only documents owned by the current user.
        """
        return Document.objects.filter(owner=self.request.user).order_by('-upload_datetime')


class DocumentDetailView(DetailView):
    """
    Detail view for a single document.
    Accessible if document is public or user is the owner or user is staff.
    """
    model = Document
    template_name = 'documents/detail.html'
    context_object_name = 'document'
    
    def get_queryset(self):
        """
        Filter documents based on visibility and user permissions.
        """
        user = self.request.user
        if user.is_authenticated and user.is_staff:
            # Staff can see all documents
            return Document.objects.all()
        elif user.is_authenticated:
            # Authenticated users can see public documents or their own
            return Document.objects.filter(
                Q(is_public=True) | Q(owner=user)
            )
        else:
            # Anonymous users can only see public documents
            return Document.objects.filter(is_public=True)
    
    def dispatch(self, request, *args, **kwargs):
        """
        Check if user has permission to view this document.
        """
        document = self.get_object()
        if not document.can_view(request.user):
            from django.contrib.auth.views import redirect_to_login
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied("You don't have permission to view this document.")
        return super().dispatch(request, *args, **kwargs)


class DocumentCreateView(LoginRequiredMixin, CreateView):
    """
    View for uploading a new document.
    Requires authentication.
    """
    model = Document
    form_class = DocumentForm
    template_name = 'documents/upload.html'
    
    def form_valid(self, form):
        """
        Set the document owner to the current user.
        """
        form.instance.owner = self.request.user
        return super().form_valid(form)
    
    def get_success_url(self):
        return reverse_lazy('document-detail', kwargs={'pk': self.object.pk})


class DocumentUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    """
    View for editing an existing document.
    Requires authentication and ownership or staff status.
    """
    model = Document
    form_class = DocumentForm
    template_name = 'documents/edit.html'
    
    def test_func(self):
        """
        Check if user can edit this document (owner or staff).
        """
        document = self.get_object()
        return document.can_edit(self.request.user)
    
    def get_success_url(self):
        return reverse_lazy('document-detail', kwargs={'pk': self.object.pk})


class DocumentDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    """
    View for deleting a document.
    Requires authentication and ownership or staff status.
    """
    model = Document
    template_name = 'documents/delete.html'
    success_url = reverse_lazy('my-documents')
    
    def test_func(self):
        """
        Check if user can delete this document (owner or staff).
        """
        document = self.get_object()
        return document.can_edit(self.request.user)
