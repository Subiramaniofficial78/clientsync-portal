from decimal import Decimal, ROUND_HALF_UP
import os

from django.contrib.auth import get_user_model
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Sum
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

User = get_user_model()


class UserProfile(models.Model):
    """Extended profile with portal role and contact metadata."""

    ROLE_ADMIN = 'admin'
    ROLE_MANAGER = 'manager'
    ROLE_TEAM = 'team_member'
    ROLE_CLIENT = 'client'
    ROLE_CHOICES = [
        (ROLE_ADMIN, 'Administrator'),
        (ROLE_MANAGER, 'Project Manager'),
        (ROLE_TEAM, 'Team Member'),
        (ROLE_CLIENT, 'Client'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_CLIENT)
    company = models.CharField(max_length=150, blank=True)
    job_title = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"

    @property
    def is_staff_role(self):
        return self.user.is_superuser or self.role in {
            self.ROLE_ADMIN,
            self.ROLE_MANAGER,
            self.ROLE_TEAM,
        }

    @property
    def can_manage_projects(self):
        return self.user.is_superuser or self.role in {self.ROLE_ADMIN, self.ROLE_MANAGER}


@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        default_role = UserProfile.ROLE_ADMIN if instance.is_superuser else UserProfile.ROLE_CLIENT
        UserProfile.objects.get_or_create(user=instance, defaults={'role': default_role})


class Project(models.Model):
    """Core client project tracked in the portal."""

    STATUS_PLANNING = 'planning'
    STATUS_ACTIVE = 'active'
    STATUS_ON_HOLD = 'on_hold'
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_PLANNING, 'Planning'),
        (STATUS_ACTIVE, 'In Progress'),
        (STATUS_ON_HOLD, 'On Hold'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    PRIORITY_LOW = 'low'
    PRIORITY_MEDIUM = 'medium'
    PRIORITY_HIGH = 'high'
    PRIORITY_URGENT = 'urgent'
    PRIORITY_CHOICES = [
        (PRIORITY_LOW, 'Low'),
        (PRIORITY_MEDIUM, 'Medium'),
        (PRIORITY_HIGH, 'High'),
        (PRIORITY_URGENT, 'Urgent'),
    ]

    name = models.CharField(max_length=200)
    code = models.CharField(max_length=30, unique=True, blank=True)
    description = models.TextField()
    client = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='client_projects',
    )
    manager = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_projects',
    )
    team_members = models.ManyToManyField(
        User,
        blank=True,
        related_name='assigned_projects',
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PLANNING)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default=PRIORITY_MEDIUM)
    start_date = models.DateField(default=timezone.localdate)
    end_date = models.DateField(null=True, blank=True)
    budget = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.code:
            year = timezone.localdate().year
            prefix = f"PRJ-{year}-"
            last = (
                Project.objects.filter(code__startswith=prefix)
                .order_by('-code')
                .values_list('code', flat=True)
                .first()
            )
            seq = 1
            if last:
                try:
                    seq = int(last.split('-')[-1]) + 1
                except ValueError:
                    seq = Project.objects.count() + 1
            self.code = f"{prefix}{seq:03d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} - {self.name}"

    @property
    def progress_percentage(self):
        """Calculate completion percentage from milestones, or tasks if no milestones exist."""
        if self.status == self.STATUS_COMPLETED:
            return 100
        milestones = list(self.milestones.all())
        if milestones:
            total = sum(
                100 if m.status == Milestone.STATUS_COMPLETED else m.completion_percentage
                for m in milestones
            )
            return round(total / len(milestones))
        tasks = list(self.tasks.all())
        if tasks:
            done_count = sum(1 for t in tasks if t.status == Task.STATUS_DONE)
            return round((done_count / len(tasks)) * 100)
        return 0

    @property
    def is_overdue(self):
        if not self.end_date or self.status in {self.STATUS_COMPLETED, self.STATUS_CANCELLED}:
            return False
        return self.end_date < timezone.localdate()

    @property
    def total_hours_logged(self):
        agg = self.time_entries.aggregate(total=Sum('hours'))
        return agg['total'] or Decimal('0.00')

    @property
    def total_invoiced(self):
        return sum(
            (inv.total_amount for inv in self.invoices.exclude(status=Invoice.STATUS_CANCELLED)),
            Decimal('0.00'),
        )

    @property
    def total_paid(self):
        return sum(
            (inv.total_amount for inv in self.invoices.filter(status=Invoice.STATUS_PAID)),
            Decimal('0.00'),
        )

    def user_has_access(self, user):
        if not user.is_authenticated:
            return False
        profile = getattr(user, 'profile', None)
        if user.is_superuser or (profile and profile.role in {UserProfile.ROLE_ADMIN, UserProfile.ROLE_MANAGER}):
            return True
        if self.client_id == user.id or self.manager_id == user.id:
            return True
        return self.team_members.filter(pk=user.pk).exists()


class Milestone(models.Model):
    """Project milestone with completion tracking."""

    STATUS_PENDING = 'pending'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_COMPLETED = 'completed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='milestones')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    completion_percentage = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    order = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['order', 'due_date', 'id']

    def save(self, *args, **kwargs):
        if self.status == self.STATUS_COMPLETED:
            self.completion_percentage = 100
            if not self.completed_at:
                self.completed_at = timezone.now()
        elif self.completion_percentage == 100:
            self.status = self.STATUS_COMPLETED
            if not self.completed_at:
                self.completed_at = timezone.now()
        else:
            self.completed_at = None
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.project.name} - {self.title}"


class Task(models.Model):
    """Actionable task assigned to a team member."""

    STATUS_TODO = 'todo'
    STATUS_IN_PROGRESS = 'in_progress'
    STATUS_REVIEW = 'review'
    STATUS_DONE = 'done'
    STATUS_CHOICES = [
        (STATUS_TODO, 'To Do'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_REVIEW, 'In Review'),
        (STATUS_DONE, 'Done'),
    ]

    PRIORITY_LOW = 'low'
    PRIORITY_MEDIUM = 'medium'
    PRIORITY_HIGH = 'high'
    PRIORITY_URGENT = 'urgent'
    PRIORITY_CHOICES = [
        (PRIORITY_LOW, 'Low'),
        (PRIORITY_MEDIUM, 'Medium'),
        (PRIORITY_HIGH, 'High'),
        (PRIORITY_URGENT, 'Urgent'),
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='tasks')
    milestone = models.ForeignKey(
        Milestone,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tasks',
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_tasks',
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_tasks',
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_TODO)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default=PRIORITY_MEDIUM)
    due_date = models.DateField(null=True, blank=True)
    estimated_hours = models.DecimalField(max_digits=6, decimal_places=2, default=Decimal('0.00'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['status', 'due_date', '-priority', '-created_at']

    def __str__(self):
        return f"{self.title} ({self.project.code})"

    @property
    def is_overdue(self):
        if not self.due_date or self.status == self.STATUS_DONE:
            return False
        return self.due_date < timezone.localdate()

    @property
    def total_hours_logged(self):
        agg = self.time_entries.aggregate(total=Sum('hours'))
        return agg['total'] or Decimal('0.00')


class TimeEntry(models.Model):
    """Time logged against a project and optionally a specific task."""

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='time_entries')
    task = models.ForeignKey(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='time_entries',
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='time_entries')
    date = models.DateField(default=timezone.localdate)
    hours = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.25')), MaxValueValidator(Decimal('24.00'))],
    )
    description = models.CharField(max_length=300)
    billable = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']
        verbose_name_plural = 'Time entries'

    def __str__(self):
        return f"{self.user.username} - {self.hours}h on {self.project.code}"


class Document(models.Model):
    """Shared project document uploaded by team or client."""

    CATEGORY_CONTRACT = 'contract'
    CATEGORY_DELIVERABLE = 'deliverable'
    CATEGORY_DESIGN = 'design'
    CATEGORY_SPEC = 'specification'
    CATEGORY_REPORT = 'report'
    CATEGORY_OTHER = 'other'
    CATEGORY_CHOICES = [
        (CATEGORY_CONTRACT, 'Contract'),
        (CATEGORY_DELIVERABLE, 'Deliverable'),
        (CATEGORY_DESIGN, 'Design Asset'),
        (CATEGORY_SPEC, 'Specification'),
        (CATEGORY_REPORT, 'Report'),
        (CATEGORY_OTHER, 'Other'),
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='documents')
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='uploaded_documents',
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default=CATEGORY_DELIVERABLE)
    file = models.FileField(upload_to='project_documents/%Y/%m/')
    version = models.CharField(max_length=20, default='1.0')
    shared_with_client = models.BooleanField(default=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.title} (v{self.version})"

    @property
    def filename(self):
        return os.path.basename(self.file.name) if self.file else ''

    @property
    def file_size_display(self):
        try:
            size = self.file.size
        except Exception:
            return '0 B'
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}" if unit != 'B' else f"{size} B"
            size /= 1024
        return f"{size:.1f} TB"


class ProjectMessage(models.Model):
    """Client & team communication message on a project."""

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='portal_messages')
    subject = models.CharField(max_length=200, blank=True)
    body = models.TextField()
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies',
    )
    attachment = models.FileField(upload_to='message_attachments/%Y/%m/', blank=True, null=True)
    is_internal = models.BooleanField(
        default=False,
        help_text='Internal notes are visible only to team members and managers.',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        label = self.subject or self.body[:40]
        return f"[{self.project.code}] {label}"


class Invoice(models.Model):
    """Client invoice tied to a project with line items and PDF export."""

    STATUS_DRAFT = 'draft'
    STATUS_SENT = 'sent'
    STATUS_PAID = 'paid'
    STATUS_OVERDUE = 'overdue'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_DRAFT, 'Draft'),
        (STATUS_SENT, 'Sent'),
        (STATUS_PAID, 'Paid'),
        (STATUS_OVERDUE, 'Overdue'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    invoice_number = models.CharField(max_length=40, unique=True, blank=True)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='invoices')
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='invoices')
    issue_date = models.DateField(default=timezone.localdate)
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00')), MaxValueValidator(Decimal('100.00'))],
    )
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_invoices',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-issue_date', '-created_at']

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            year = (self.issue_date or timezone.localdate()).year
            prefix = f"INV-{year}-"
            last = (
                Invoice.objects.filter(invoice_number__startswith=prefix)
                .order_by('-invoice_number')
                .values_list('invoice_number', flat=True)
                .first()
            )
            seq = 1
            if last:
                try:
                    seq = int(last.split('-')[-1]) + 1
                except ValueError:
                    seq = Invoice.objects.count() + 1
            self.invoice_number = f"{prefix}{seq:04d}"
        if self.status == self.STATUS_PAID and not self.paid_at:
            self.paid_at = timezone.now()
        elif self.status != self.STATUS_PAID:
            self.paid_at = None
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.invoice_number} ({self.get_status_display()})"

    @property
    def subtotal(self):
        total = sum((item.line_total for item in self.items.all()), Decimal('0.00'))
        return total.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    @property
    def tax_amount(self):
        tax = (self.subtotal * self.tax_rate) / Decimal('100.00')
        return tax.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    @property
    def total_amount(self):
        return (self.subtotal + self.tax_amount).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    @property
    def is_overdue(self):
        if self.status in {self.STATUS_PAID, self.STATUS_CANCELLED, self.STATUS_DRAFT}:
            return False
        return self.due_date < timezone.localdate()


class InvoiceItem(models.Model):
    """Individual line item on an invoice."""

    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name='items')
    description = models.CharField(max_length=255)
    quantity = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal('1.00'),
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
    )

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f"{self.description} x {self.quantity}"

    @property
    def line_total(self):
        return (self.quantity * self.unit_price).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
