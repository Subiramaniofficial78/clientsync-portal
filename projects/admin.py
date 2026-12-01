from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin

from .models import (
    Document,
    Invoice,
    InvoiceItem,
    Milestone,
    Project,
    ProjectMessage,
    Task,
    TimeEntry,
    UserProfile,
)


class ProjectResource(resources.ModelResource):
    class Meta:
        model = Project
        fields = (
            'id',
            'code',
            'name',
            'client__username',
            'manager__username',
            'status',
            'priority',
            'start_date',
            'end_date',
            'budget',
        )


class TaskResource(resources.ModelResource):
    class Meta:
        model = Task
        fields = (
            'id',
            'project__code',
            'title',
            'assigned_to__username',
            'status',
            'priority',
            'due_date',
            'estimated_hours',
        )


class InvoiceResource(resources.ModelResource):
    class Meta:
        model = Invoice
        fields = (
            'id',
            'invoice_number',
            'project__code',
            'client__username',
            'issue_date',
            'due_date',
            'status',
            'tax_rate',
        )


class TimeEntryResource(resources.ModelResource):
    class Meta:
        model = TimeEntry
        fields = (
            'id',
            'project__code',
            'task__title',
            'user__username',
            'date',
            'hours',
            'billable',
            'description',
        )


class MilestoneInline(admin.TabularInline):
    model = Milestone
    extra = 1


class InvoiceItemInline(admin.TabularInline):
    model = InvoiceItem
    extra = 1


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'company', 'job_title', 'phone')
    list_filter = ('role',)
    search_fields = ('user__username', 'user__email', 'company')


@admin.register(Project)
class ProjectAdmin(ImportExportModelAdmin):
    resource_class = ProjectResource
    list_display = ('code', 'name', 'client', 'manager', 'status', 'priority', 'start_date', 'end_date')
    list_filter = ('status', 'priority')
    search_fields = ('code', 'name', 'client__username', 'description')
    filter_horizontal = ('team_members',)
    inlines = [MilestoneInline]


@admin.register(Milestone)
class MilestoneAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'status', 'completion_percentage', 'due_date', 'order')
    list_filter = ('status',)
    search_fields = ('title', 'project__name', 'project__code')


@admin.register(Task)
class TaskAdmin(ImportExportModelAdmin):
    resource_class = TaskResource
    list_display = ('title', 'project', 'assigned_to', 'status', 'priority', 'due_date')
    list_filter = ('status', 'priority')
    search_fields = ('title', 'project__name', 'assigned_to__username')


@admin.register(TimeEntry)
class TimeEntryAdmin(ImportExportModelAdmin):
    resource_class = TimeEntryResource
    list_display = ('project', 'task', 'user', 'date', 'hours', 'billable')
    list_filter = ('billable', 'date')
    search_fields = ('project__name', 'user__username', 'description')


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'category', 'version', 'shared_with_client', 'uploaded_by', 'uploaded_at')
    list_filter = ('category', 'shared_with_client')
    search_fields = ('title', 'project__name', 'description')


@admin.register(ProjectMessage)
class ProjectMessageAdmin(admin.ModelAdmin):
    list_display = ('project', 'sender', 'subject', 'is_internal', 'created_at')
    list_filter = ('is_internal', 'created_at')
    search_fields = ('subject', 'body', 'project__name', 'sender__username')


@admin.register(Invoice)
class InvoiceAdmin(ImportExportModelAdmin):
    resource_class = InvoiceResource
    list_display = ('invoice_number', 'project', 'client', 'issue_date', 'due_date', 'status')
    list_filter = ('status', 'issue_date')
    search_fields = ('invoice_number', 'project__name', 'client__username')
    inlines = [InvoiceItemInline]
