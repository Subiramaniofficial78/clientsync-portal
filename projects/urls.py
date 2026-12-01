from django.urls import path

from . import views

app_name = 'projects'

urlpatterns = [
    # Authentication & Profile
    path('login/', views.PortalLoginView.as_view(), name='login'),
    path('logout/', views.PortalLogoutView.as_view(), name='logout'),
    path('register/', views.RegisterView.as_view(), name='register'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    # Dashboard
    path('', views.DashboardView.as_view(), name='dashboard'),
    # Projects
    path('projects/', views.ProjectListView.as_view(), name='project_list'),
    path('projects/create/', views.ProjectCreateView.as_view(), name='project_create'),
    path('projects/<int:pk>/', views.ProjectDetailView.as_view(), name='project_detail'),
    path('projects/<int:pk>/edit/', views.ProjectUpdateView.as_view(), name='project_update'),
    path('projects/<int:pk>/delete/', views.ProjectDeleteView.as_view(), name='project_delete'),
    path('projects/<int:pk>/team/', views.ProjectTeamUpdateView.as_view(), name='project_team'),
    # Milestones
    path('projects/<int:project_pk>/milestones/add/', views.MilestoneCreateView.as_view(), name='milestone_create'),
    path('milestones/<int:pk>/edit/', views.MilestoneUpdateView.as_view(), name='milestone_update'),
    path('milestones/<int:pk>/delete/', views.MilestoneDeleteView.as_view(), name='milestone_delete'),
    path('milestones/<int:pk>/toggle/', views.MilestoneToggleView.as_view(), name='milestone_toggle'),
    # Tasks
    path('tasks/', views.TaskListView.as_view(), name='task_list'),
    path('tasks/create/', views.TaskCreateView.as_view(), name='task_create'),
    path('tasks/<int:pk>/edit/', views.TaskUpdateView.as_view(), name='task_update'),
    path('tasks/<int:pk>/delete/', views.TaskDeleteView.as_view(), name='task_delete'),
    path('tasks/<int:pk>/status/', views.TaskStatusUpdateView.as_view(), name='task_status'),
    # Documents
    path('documents/', views.DocumentListView.as_view(), name='document_list'),
    path('documents/upload/', views.DocumentUploadView.as_view(), name='document_upload'),
    path('documents/<int:pk>/download/', views.DocumentDownloadView.as_view(), name='document_download'),
    path('documents/<int:pk>/toggle-share/', views.DocumentToggleShareView.as_view(), name='document_toggle_share'),
    path('documents/<int:pk>/delete/', views.DocumentDeleteView.as_view(), name='document_delete'),
    # Communication
    path('messages/', views.MessageListView.as_view(), name='message_list'),
    path('messages/post/', views.ProjectMessageCreateView.as_view(), name='message_create'),
    path('projects/<int:project_pk>/messages/post/', views.ProjectMessageCreateView.as_view(), name='project_message_create'),
    path('messages/<int:pk>/delete/', views.ProjectMessageDeleteView.as_view(), name='message_delete'),
    # Time Tracking
    path('time/', views.TimeEntryListView.as_view(), name='time_entry_list'),
    path('time/log/', views.TimeEntryCreateView.as_view(), name='time_entry_create'),
    path('time/<int:pk>/delete/', views.TimeEntryDeleteView.as_view(), name='time_entry_delete'),
    # Invoicing & PDF Export
    path('invoices/', views.InvoiceListView.as_view(), name='invoice_list'),
    path('invoices/create/', views.InvoiceCreateView.as_view(), name='invoice_create'),
    path('invoices/<int:pk>/', views.InvoiceDetailView.as_view(), name='invoice_detail'),
    path('invoices/<int:pk>/edit/', views.InvoiceUpdateView.as_view(), name='invoice_update'),
    path('invoices/<int:pk>/status/', views.InvoiceStatusUpdateView.as_view(), name='invoice_status'),
    path('invoices/<int:pk>/pdf/', views.InvoicePDFView.as_view(), name='invoice_pdf'),
    # Reports & Analytics
    path('reports/', views.ReportsView.as_view(), name='reports'),
    path('reports/export-csv/', views.ReportsExportCSVView.as_view(), name='reports_export_csv'),
]
