from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import (
    DocumentViewSet,
    InvoiceViewSet,
    MilestoneViewSet,
    ProjectMessageViewSet,
    ProjectViewSet,
    TaskViewSet,
    TimeEntryViewSet,
)

router = DefaultRouter()
router.register('projects', ProjectViewSet, basename='api-project')
router.register('milestones', MilestoneViewSet, basename='api-milestone')
router.register('tasks', TaskViewSet, basename='api-task')
router.register('time-entries', TimeEntryViewSet, basename='api-time-entry')
router.register('documents', DocumentViewSet, basename='api-document')
router.register('messages', ProjectMessageViewSet, basename='api-message')
router.register('invoices', InvoiceViewSet, basename='api-invoice')

urlpatterns = [
    path('', include(router.urls)),
]
