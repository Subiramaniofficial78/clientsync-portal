from rest_framework import permissions, viewsets

from .permissions import (
    accessible_documents_for,
    accessible_invoices_for,
    accessible_messages_for,
    accessible_milestones_for,
    accessible_projects_for,
    accessible_tasks_for,
    accessible_time_entries_for,
    is_manager_or_admin,
)
from .serializers import (
    DocumentSerializer,
    InvoiceSerializer,
    MilestoneSerializer,
    ProjectMessageSerializer,
    ProjectSerializer,
    TaskSerializer,
    TimeEntrySerializer,
)


class ManagerWriteOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return is_manager_or_admin(request.user)


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    permission_classes = [ManagerWriteOrReadOnly]

    def get_queryset(self):
        return accessible_projects_for(self.request.user)


class MilestoneViewSet(viewsets.ModelViewSet):
    serializer_class = MilestoneSerializer
    permission_classes = [ManagerWriteOrReadOnly]

    def get_queryset(self):
        return accessible_milestones_for(self.request.user)


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return accessible_tasks_for(self.request.user)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class TimeEntryViewSet(viewsets.ModelViewSet):
    serializer_class = TimeEntrySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return accessible_time_entries_for(self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class DocumentViewSet(viewsets.ModelViewSet):
    serializer_class = DocumentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return accessible_documents_for(self.request.user)

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)


class ProjectMessageViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectMessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return accessible_messages_for(self.request.user)

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)


class InvoiceViewSet(viewsets.ModelViewSet):
    serializer_class = InvoiceSerializer
    permission_classes = [ManagerWriteOrReadOnly]

    def get_queryset(self):
        return accessible_invoices_for(self.request.user)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
