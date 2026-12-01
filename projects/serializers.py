from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import (
    Document,
    Invoice,
    InvoiceItem,
    Milestone,
    Project,
    ProjectMessage,
    Task,
    TimeEntry,
)

User = get_user_model()


class UserSummarySerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    role = serializers.CharField(source='profile.role', read_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'full_name', 'email', 'role')

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username


class MilestoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Milestone
        fields = (
            'id',
            'project',
            'title',
            'description',
            'due_date',
            'status',
            'completion_percentage',
            'completed_at',
            'order',
        )


class TaskSerializer(serializers.ModelSerializer):
    assigned_to_name = serializers.SerializerMethodField()
    project_code = serializers.CharField(source='project.code', read_only=True)

    class Meta:
        model = Task
        fields = (
            'id',
            'project',
            'project_code',
            'milestone',
            'title',
            'description',
            'assigned_to',
            'assigned_to_name',
            'status',
            'priority',
            'due_date',
            'estimated_hours',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('created_at', 'updated_at')

    def get_assigned_to_name(self, obj):
        if obj.assigned_to:
            return obj.assigned_to.get_full_name() or obj.assigned_to.username
        return None


class ProjectSerializer(serializers.ModelSerializer):
    client_detail = UserSummarySerializer(source='client', read_only=True)
    manager_detail = UserSummarySerializer(source='manager', read_only=True)
    progress_percentage = serializers.IntegerField(read_only=True)
    total_hours_logged = serializers.DecimalField(max_digits=8, decimal_places=2, read_only=True)

    class Meta:
        model = Project
        fields = (
            'id',
            'code',
            'name',
            'description',
            'client',
            'client_detail',
            'manager',
            'manager_detail',
            'team_members',
            'status',
            'priority',
            'start_date',
            'end_date',
            'budget',
            'progress_percentage',
            'total_hours_logged',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('code', 'created_at', 'updated_at')


class TimeEntrySerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = TimeEntry
        fields = (
            'id',
            'project',
            'task',
            'user',
            'user_name',
            'date',
            'hours',
            'description',
            'billable',
            'created_at',
        )
        read_only_fields = ('user', 'created_at')

    def get_user_name(self, obj):
        return obj.user.get_full_name() or obj.user.username


class DocumentSerializer(serializers.ModelSerializer):
    filename = serializers.CharField(read_only=True)

    class Meta:
        model = Document
        fields = (
            'id',
            'project',
            'uploaded_by',
            'title',
            'description',
            'category',
            'file',
            'filename',
            'version',
            'shared_with_client',
            'uploaded_at',
        )
        read_only_fields = ('uploaded_by', 'uploaded_at')


class ProjectMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.SerializerMethodField()

    class Meta:
        model = ProjectMessage
        fields = (
            'id',
            'project',
            'sender',
            'sender_name',
            'subject',
            'body',
            'parent',
            'is_internal',
            'created_at',
        )
        read_only_fields = ('sender', 'created_at')

    def get_sender_name(self, obj):
        return obj.sender.get_full_name() or obj.sender.username


class InvoiceItemSerializer(serializers.ModelSerializer):
    line_total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = InvoiceItem
        fields = ('id', 'description', 'quantity', 'unit_price', 'line_total')


class InvoiceSerializer(serializers.ModelSerializer):
    items = InvoiceItemSerializer(many=True, read_only=True)
    subtotal = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    tax_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    total_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Invoice
        fields = (
            'id',
            'invoice_number',
            'project',
            'client',
            'issue_date',
            'due_date',
            'status',
            'tax_rate',
            'subtotal',
            'tax_amount',
            'total_amount',
            'notes',
            'items',
            'created_at',
            'paid_at',
        )
        read_only_fields = ('invoice_number', 'created_at', 'paid_at')
