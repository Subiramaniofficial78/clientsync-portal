import csv
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.db import transaction
from django.db.models import Q, Sum
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, DeleteView, DetailView, ListView, TemplateView, UpdateView

from .forms import (
    DocumentForm,
    InvoiceForm,
    InvoiceItemFormSet,
    MilestoneForm,
    PortalRegistrationForm,
    ProfileUpdateForm,
    ProjectForm,
    ProjectMessageForm,
    ProjectTeamForm,
    TaskForm,
    TimeEntryForm,
)
from .models import Document, Invoice, Milestone, Project, ProjectMessage, Task, TimeEntry, UserProfile
from .pdf_utils import generate_invoice_pdf
from .permissions import (
    accessible_documents_for,
    accessible_invoices_for,
    accessible_messages_for,
    accessible_milestones_for,
    accessible_projects_for,
    accessible_tasks_for,
    accessible_time_entries_for,
    is_manager_or_admin,
    is_staff_member,
)


class ManagerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Restrict view access to administrators and project managers."""

    def test_func(self):
        return is_manager_or_admin(self.request.user)

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(self.request, 'You do not have permission to perform that action.')
            return redirect('projects:dashboard')
        return super().handle_no_permission()


class StaffMemberRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Restrict view access to internal team members, managers, and admins."""

    def test_func(self):
        return is_staff_member(self.request.user)

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            messages.error(self.request, 'This section is restricted to internal team members.')
            return redirect('projects:dashboard')
        return super().handle_no_permission()


class PortalLoginView(LoginView):
    template_name = 'registration/login.html'
    redirect_authenticated_user = True


class PortalLogoutView(LogoutView):
    next_page = reverse_lazy('projects:login')


class RegisterView(CreateView):
    form_class = PortalRegistrationForm
    template_name = 'registration/register.html'
    success_url = reverse_lazy('projects:dashboard')

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('projects:dashboard')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(self.request, user)
        messages.success(self.request, 'Welcome to ClientSync Portal! Your account is ready.')
        return redirect(self.success_url)


class ProfileView(LoginRequiredMixin, View):
    template_name = 'projects/profile.html'

    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        form = ProfileUpdateForm(instance=profile, user=request.user)
        return render(request, self.template_name, {'form': form, 'profile': profile})

    def post(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        form = ProfileUpdateForm(request.POST, request.FILES, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('projects:profile')
        return render(request, self.template_name, {'form': form, 'profile': profile})


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'projects/dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        projects = accessible_projects_for(user)
        tasks = accessible_tasks_for(user)
        milestones = accessible_milestones_for(user)
        documents = accessible_documents_for(user)
        messages_qs = accessible_messages_for(user)
        invoices = accessible_invoices_for(user)
        time_entries = accessible_time_entries_for(user)

        open_tasks = tasks.exclude(status=Task.STATUS_DONE)
        total_hours = time_entries.aggregate(total=Sum('hours'))['total'] or Decimal('0.00')
        paid_revenue = sum(
            (inv.total_amount for inv in invoices.filter(status=Invoice.STATUS_PAID)),
            Decimal('0.00'),
        )
        outstanding_amount = sum(
            (inv.total_amount for inv in invoices.filter(status__in=[Invoice.STATUS_SENT, Invoice.STATUS_OVERDUE])),
            Decimal('0.00'),
        )

        ctx.update(
            {
                'projects': projects[:6],
                'total_projects': projects.count(),
                'active_projects_count': projects.filter(status=Project.STATUS_ACTIVE).count(),
                'completed_projects_count': projects.filter(status=Project.STATUS_COMPLETED).count(),
                'open_tasks_count': open_tasks.count(),
                'done_tasks_count': tasks.filter(status=Task.STATUS_DONE).count(),
                'upcoming_tasks': open_tasks.order_by('due_date')[:6],
                'upcoming_milestones': milestones.exclude(status=Milestone.STATUS_COMPLETED)[:5],
                'recent_documents': documents[:5],
                'recent_messages': messages_qs.filter(parent__isnull=True)[:5],
                'recent_invoices': invoices[:5],
                'total_hours': total_hours,
                'paid_revenue': paid_revenue,
                'outstanding_amount': outstanding_amount,
                'task_chart_data': {
                    'todo': tasks.filter(status=Task.STATUS_TODO).count(),
                    'in_progress': tasks.filter(status=Task.STATUS_IN_PROGRESS).count(),
                    'review': tasks.filter(status=Task.STATUS_REVIEW).count(),
                    'done': tasks.filter(status=Task.STATUS_DONE).count(),
                },
                'project_chart_data': {
                    'planning': projects.filter(status=Project.STATUS_PLANNING).count(),
                    'active': projects.filter(status=Project.STATUS_ACTIVE).count(),
                    'on_hold': projects.filter(status=Project.STATUS_ON_HOLD).count(),
                    'completed': projects.filter(status=Project.STATUS_COMPLETED).count(),
                },
            }
        )
        return ctx


class ProjectListView(LoginRequiredMixin, ListView):
    model = Project
    template_name = 'projects/project_list.html'
    context_object_name = 'projects'
    paginate_by = 12

    def get_queryset(self):
        qs = accessible_projects_for(self.request.user)
        q = self.request.GET.get('q', '').strip()
        status = self.request.GET.get('status', '').strip()
        priority = self.request.GET.get('priority', '').strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(code__icontains=q) | Q(description__icontains=q))
        if status:
            qs = qs.filter(status=status)
        if priority:
            qs = qs.filter(priority=priority)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['status_choices'] = Project.STATUS_CHOICES
        ctx['priority_choices'] = Project.PRIORITY_CHOICES
        ctx['selected_status'] = self.request.GET.get('status', '')
        ctx['selected_priority'] = self.request.GET.get('priority', '')
        ctx['search_query'] = self.request.GET.get('q', '')
        return ctx


class ProjectDetailView(LoginRequiredMixin, DetailView):
    model = Project
    template_name = 'projects/project_detail.html'
    context_object_name = 'project'

    def get_queryset(self):
        return accessible_projects_for(self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        project = self.object
        user = self.request.user
        staff = is_staff_member(user)

        documents = project.documents.select_related('uploaded_by')
        if not staff:
            documents = documents.filter(Q(shared_with_client=True) | Q(uploaded_by=user))

        messages_qs = project.messages.select_related('sender').prefetch_related('replies__sender').filter(
            parent__isnull=True
        )
        if not staff:
            messages_qs = messages_qs.filter(is_internal=False)

        invoices = project.invoices.prefetch_related('items')
        if not staff:
            invoices = invoices.exclude(status=Invoice.STATUS_DRAFT)

        ctx.update(
            {
                'milestones': project.milestones.all(),
                'tasks': project.tasks.select_related('assigned_to', 'milestone'),
                'documents': documents,
                'project_messages': messages_qs,
                'time_entries': project.time_entries.select_related('user', 'task')[:20],
                'invoices': invoices,
                'milestone_form': MilestoneForm(),
                'task_form': TaskForm(project=project, initial={'project': project}),
                'document_form': DocumentForm(initial={'project': project}),
                'message_form': ProjectMessageForm(can_mark_internal=staff),
                'time_form': TimeEntryForm(initial={'project': project}),
                'active_tab': self.request.GET.get('tab', 'overview'),
            }
        )
        return ctx


class ProjectCreateView(ManagerRequiredMixin, CreateView):
    model = Project
    form_class = ProjectForm
    template_name = 'projects/project_form.html'

    def form_valid(self, form):
        if not form.instance.manager:
            form.instance.manager = self.request.user
        messages.success(self.request, f'Project "{form.instance.name}" created successfully.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('projects:project_detail', kwargs={'pk': self.object.pk})


class ProjectUpdateView(ManagerRequiredMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = 'projects/project_form.html'

    def get_queryset(self):
        return accessible_projects_for(self.request.user)

    def form_valid(self, form):
        messages.success(self.request, f'Project "{form.instance.name}" updated successfully.')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('projects:project_detail', kwargs={'pk': self.object.pk})


class ProjectDeleteView(ManagerRequiredMixin, DeleteView):
    model = Project
    template_name = 'projects/confirm_delete.html'
    success_url = reverse_lazy('projects:project_list')

    def get_queryset(self):
        return accessible_projects_for(self.request.user)

    def form_valid(self, form):
        messages.success(self.request, f'Project "{self.object.name}" deleted.')
        return super().form_valid(form)


class ProjectTeamUpdateView(ManagerRequiredMixin, UpdateView):
    model = Project
    form_class = ProjectTeamForm
    template_name = 'projects/project_team_form.html'

    def get_queryset(self):
        return accessible_projects_for(self.request.user)

    def form_valid(self, form):
        messages.success(self.request, 'Project team members updated.')
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse('projects:project_detail', kwargs={'pk': self.object.pk})}?tab=team"


class MilestoneCreateView(StaffMemberRequiredMixin, View):
    def post(self, request, project_pk):
        project = get_object_or_404(accessible_projects_for(request.user), pk=project_pk)
        form = MilestoneForm(request.POST)
        if form.is_valid():
            milestone = form.save(commit=False)
            milestone.project = project
            milestone.save()
            messages.success(request, f'Milestone "{milestone.title}" added.')
        else:
            messages.error(request, 'Could not add milestone. Please check the form fields.')
        return redirect(f"{reverse('projects:project_detail', kwargs={'pk': project.pk})}?tab=milestones")


class MilestoneUpdateView(StaffMemberRequiredMixin, UpdateView):
    model = Milestone
    form_class = MilestoneForm
    template_name = 'projects/milestone_form.html'

    def get_queryset(self):
        return accessible_milestones_for(self.request.user)

    def form_valid(self, form):
        messages.success(self.request, 'Milestone updated.')
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse('projects:project_detail', kwargs={'pk': self.object.project_id})}?tab=milestones"


class MilestoneDeleteView(StaffMemberRequiredMixin, DeleteView):
    model = Milestone
    template_name = 'projects/confirm_delete.html'

    def get_queryset(self):
        return accessible_milestones_for(self.request.user)

    def get_success_url(self):
        messages.success(self.request, 'Milestone deleted.')
        return f"{reverse('projects:project_detail', kwargs={'pk': self.object.project_id})}?tab=milestones"


class MilestoneToggleView(StaffMemberRequiredMixin, View):
    def post(self, request, pk):
        milestone = get_object_or_404(accessible_milestones_for(request.user), pk=pk)
        if milestone.status == Milestone.STATUS_COMPLETED:
            milestone.status = Milestone.STATUS_IN_PROGRESS
            milestone.completion_percentage = 50
        else:
            milestone.status = Milestone.STATUS_COMPLETED
            milestone.completion_percentage = 100
        milestone.save()
        messages.success(request, f'Milestone "{milestone.title}" marked as {milestone.get_status_display()}.')
        return redirect(f"{reverse('projects:project_detail', kwargs={'pk': milestone.project_id})}?tab=milestones")


class TaskListView(LoginRequiredMixin, ListView):
    model = Task
    template_name = 'projects/task_list.html'
    context_object_name = 'tasks'

    def get_queryset(self):
        qs = accessible_tasks_for(self.request.user)
        q = self.request.GET.get('q', '').strip()
        status = self.request.GET.get('status', '').strip()
        priority = self.request.GET.get('priority', '').strip()
        project_id = self.request.GET.get('project', '').strip()
        mine = self.request.GET.get('mine', '').strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        if status:
            qs = qs.filter(status=status)
        if priority:
            qs = qs.filter(priority=priority)
        if project_id:
            qs = qs.filter(project_id=project_id)
        if mine == '1':
            qs = qs.filter(assigned_to=self.request.user)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tasks = ctx['tasks']
        ctx.update(
            {
                'projects_list': accessible_projects_for(self.request.user),
                'status_choices': Task.STATUS_CHOICES,
                'priority_choices': Task.PRIORITY_CHOICES,
                'selected_status': self.request.GET.get('status', ''),
                'selected_priority': self.request.GET.get('priority', ''),
                'selected_project': self.request.GET.get('project', ''),
                'search_query': self.request.GET.get('q', ''),
                'view_mode': self.request.GET.get('view', 'board'),
                'board_columns': [
                    ('todo', 'To Do', 'secondary', [t for t in tasks if t.status == Task.STATUS_TODO]),
                    ('in_progress', 'In Progress', 'info', [t for t in tasks if t.status == Task.STATUS_IN_PROGRESS]),
                    ('review', 'In Review', 'warning', [t for t in tasks if t.status == Task.STATUS_REVIEW]),
                    ('done', 'Done', 'success', [t for t in tasks if t.status == Task.STATUS_DONE]),
                ],
            }
        )
        return ctx


class TaskCreateView(StaffMemberRequiredMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = 'projects/task_form.html'

    def get_initial(self):
        initial = super().get_initial()
        project_id = self.request.GET.get('project')
        if project_id:
            initial['project'] = project_id
        return initial

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['project'].queryset = accessible_projects_for(self.request.user)
        return form

    def form_valid(self, form):
        if not accessible_projects_for(self.request.user).filter(pk=form.instance.project_id).exists():
            raise Http404('Project not found')
        form.instance.created_by = self.request.user
        messages.success(self.request, f'Task "{form.instance.title}" created.')
        return super().form_valid(form)

    def get_success_url(self):
        next_url = self.request.POST.get('next') or self.request.GET.get('next')
        if next_url:
            return next_url
        return f"{reverse('projects:project_detail', kwargs={'pk': self.object.project_id})}?tab=tasks"


class TaskUpdateView(StaffMemberRequiredMixin, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = 'projects/task_form.html'

    def get_queryset(self):
        return accessible_tasks_for(self.request.user)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['project'].queryset = accessible_projects_for(self.request.user)
        return form

    def form_valid(self, form):
        messages.success(self.request, f'Task "{form.instance.title}" updated.')
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse('projects:project_detail', kwargs={'pk': self.object.project_id})}?tab=tasks"


class TaskDeleteView(StaffMemberRequiredMixin, DeleteView):
    model = Task
    template_name = 'projects/confirm_delete.html'

    def get_queryset(self):
        return accessible_tasks_for(self.request.user)

    def get_success_url(self):
        messages.success(self.request, 'Task deleted.')
        return reverse('projects:task_list')


class TaskStatusUpdateView(StaffMemberRequiredMixin, View):
    def post(self, request, pk):
        task = get_object_or_404(accessible_tasks_for(request.user), pk=pk)
        new_status = request.POST.get('status')
        valid_statuses = {choice[0] for choice in Task.STATUS_CHOICES}
        if new_status not in valid_statuses:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': 'Invalid status'}, status=400)
            messages.error(request, 'Invalid task status.')
            return redirect('projects:task_list')
        task.status = new_status
        task.save()
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse(
                {
                    'id': task.id,
                    'status': task.status,
                    'status_display': task.get_status_display(),
                    'project_progress': task.project.progress_percentage,
                }
            )
        messages.success(request, f'Task "{task.title}" moved to {task.get_status_display()}.')
        return redirect(request.POST.get('next') or 'projects:task_list')


class DocumentListView(LoginRequiredMixin, ListView):
    model = Document
    template_name = 'projects/document_list.html'
    context_object_name = 'documents'
    paginate_by = 15

    def get_queryset(self):
        qs = accessible_documents_for(self.request.user)
        q = self.request.GET.get('q', '').strip()
        category = self.request.GET.get('category', '').strip()
        project_id = self.request.GET.get('project', '').strip()
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q))
        if category:
            qs = qs.filter(category=category)
        if project_id:
            qs = qs.filter(project_id=project_id)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        form = DocumentForm()
        form.fields['project'].queryset = accessible_projects_for(self.request.user)
        ctx.update(
            {
                'upload_form': form,
                'projects_list': accessible_projects_for(self.request.user),
                'category_choices': Document.CATEGORY_CHOICES,
                'selected_category': self.request.GET.get('category', ''),
                'selected_project': self.request.GET.get('project', ''),
                'search_query': self.request.GET.get('q', ''),
            }
        )
        return ctx


class DocumentUploadView(LoginRequiredMixin, View):
    def post(self, request):
        form = DocumentForm(request.POST, request.FILES)
        form.fields['project'].queryset = accessible_projects_for(request.user)
        if form.is_valid():
            doc = form.save(commit=False)
            doc.uploaded_by = request.user
            if not is_staff_member(request.user):
                doc.shared_with_client = True
            doc.save()
            messages.success(request, f'Document "{doc.title}" uploaded.')
            next_url = request.POST.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('projects:document_list')
        messages.error(request, 'Failed to upload document. Please check all required fields.')
        return redirect(request.POST.get('next') or 'projects:document_list')


class DocumentDownloadView(LoginRequiredMixin, View):
    def get(self, request, pk):
        doc = get_object_or_404(accessible_documents_for(request.user), pk=pk)
        if not doc.file:
            raise Http404('Document file not found')
        return FileResponse(doc.file.open('rb'), as_attachment=True, filename=doc.filename)


class DocumentToggleShareView(StaffMemberRequiredMixin, View):
    def post(self, request, pk):
        doc = get_object_or_404(accessible_documents_for(request.user), pk=pk)
        doc.shared_with_client = not doc.shared_with_client
        doc.save()
        state = 'shared with client' if doc.shared_with_client else 'hidden from client'
        messages.success(request, f'"{doc.title}" is now {state}.')
        return redirect(request.POST.get('next') or 'projects:document_list')


class DocumentDeleteView(LoginRequiredMixin, DeleteView):
    model = Document
    template_name = 'projects/confirm_delete.html'
    success_url = reverse_lazy('projects:document_list')

    def get_queryset(self):
        qs = accessible_documents_for(self.request.user)
        if is_manager_or_admin(self.request.user):
            return qs
        return qs.filter(uploaded_by=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, f'Document "{self.object.title}" deleted.')
        return super().form_valid(form)


class MessageListView(LoginRequiredMixin, ListView):
    model = ProjectMessage
    template_name = 'projects/message_list.html'
    context_object_name = 'threads'
    paginate_by = 15

    def get_queryset(self):
        qs = accessible_messages_for(self.request.user).filter(parent__isnull=True).prefetch_related('replies__sender')
        project_id = self.request.GET.get('project', '').strip()
        if project_id:
            qs = qs.filter(project_id=project_id)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(
            {
                'projects_list': accessible_projects_for(self.request.user),
                'selected_project': self.request.GET.get('project', ''),
                'message_form': ProjectMessageForm(can_mark_internal=is_staff_member(self.request.user)),
            }
        )
        return ctx


class ProjectMessageCreateView(LoginRequiredMixin, View):
    def post(self, request, project_pk=None):
        proj_id = project_pk or request.POST.get('project')
        project = get_object_or_404(accessible_projects_for(request.user), pk=proj_id)
        staff = is_staff_member(request.user)
        form = ProjectMessageForm(request.POST, request.FILES, can_mark_internal=staff)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.project = project
            msg.sender = request.user
            parent_id = request.POST.get('parent_id')
            if parent_id:
                parent_msg = get_object_or_404(accessible_messages_for(request.user), pk=parent_id, project=project)
                msg.parent = parent_msg
                if not staff:
                    msg.is_internal = False
            if not staff:
                msg.is_internal = False
            msg.save()
            messages.success(request, 'Message posted.')
        else:
            messages.error(request, 'Please enter a message body before posting.')
        next_url = request.POST.get('next')
        if next_url:
            return redirect(next_url)
        return redirect(f"{reverse('projects:project_detail', kwargs={'pk': project.pk})}?tab=messages")


class ProjectMessageDeleteView(LoginRequiredMixin, DeleteView):
    model = ProjectMessage
    template_name = 'projects/confirm_delete.html'

    def get_queryset(self):
        qs = accessible_messages_for(self.request.user)
        if is_manager_or_admin(self.request.user):
            return qs
        return qs.filter(sender=self.request.user)

    def get_success_url(self):
        messages.success(self.request, 'Message deleted.')
        return f"{reverse('projects:project_detail', kwargs={'pk': self.object.project_id})}?tab=messages"


class TimeEntryListView(LoginRequiredMixin, ListView):
    model = TimeEntry
    template_name = 'projects/time_entry_list.html'
    context_object_name = 'entries'
    paginate_by = 20

    def get_queryset(self):
        qs = accessible_time_entries_for(self.request.user)
        project_id = self.request.GET.get('project', '').strip()
        if project_id:
            qs = qs.filter(project_id=project_id)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        qs = self.get_queryset()
        form = TimeEntryForm()
        form.fields['project'].queryset = accessible_projects_for(self.request.user)
        form.fields['task'].queryset = accessible_tasks_for(self.request.user)
        total_hours = qs.aggregate(total=Sum('hours'))['total'] or Decimal('0.00')
        billable_hours = qs.filter(billable=True).aggregate(total=Sum('hours'))['total'] or Decimal('0.00')
        ctx.update(
            {
                'time_form': form,
                'projects_list': accessible_projects_for(self.request.user),
                'selected_project': self.request.GET.get('project', ''),
                'total_hours': total_hours,
                'billable_hours': billable_hours,
            }
        )
        return ctx


class TimeEntryCreateView(StaffMemberRequiredMixin, View):
    def post(self, request):
        form = TimeEntryForm(request.POST)
        form.fields['project'].queryset = accessible_projects_for(request.user)
        form.fields['task'].queryset = accessible_tasks_for(request.user)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.user = request.user
            entry.save()
            messages.success(request, f'Logged {entry.hours} hours on {entry.project.code}.')
        else:
            messages.error(request, 'Could not log time entry. Please check the values.')
        return redirect(request.POST.get('next') or 'projects:time_entry_list')


class TimeEntryDeleteView(StaffMemberRequiredMixin, DeleteView):
    model = TimeEntry
    template_name = 'projects/confirm_delete.html'
    success_url = reverse_lazy('projects:time_entry_list')

    def get_queryset(self):
        qs = accessible_time_entries_for(self.request.user)
        if is_manager_or_admin(self.request.user):
            return qs
        return qs.filter(user=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, 'Time entry removed.')
        return super().form_valid(form)


class InvoiceListView(LoginRequiredMixin, ListView):
    model = Invoice
    template_name = 'projects/invoice_list.html'
    context_object_name = 'invoices'
    paginate_by = 15

    def get_queryset(self):
        qs = accessible_invoices_for(self.request.user)
        status = self.request.GET.get('status', '').strip()
        project_id = self.request.GET.get('project', '').strip()
        if status:
            qs = qs.filter(status=status)
        if project_id:
            qs = qs.filter(project_id=project_id)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        all_invoices = list(accessible_invoices_for(self.request.user))
        ctx.update(
            {
                'status_choices': Invoice.STATUS_CHOICES,
                'selected_status': self.request.GET.get('status', ''),
                'selected_project': self.request.GET.get('project', ''),
                'projects_list': accessible_projects_for(self.request.user),
                'paid_total': sum((i.total_amount for i in all_invoices if i.status == Invoice.STATUS_PAID), Decimal('0.00')),
                'outstanding_total': sum(
                    (i.total_amount for i in all_invoices if i.status in {Invoice.STATUS_SENT, Invoice.STATUS_OVERDUE}),
                    Decimal('0.00'),
                ),
            }
        )
        return ctx


class InvoiceDetailView(LoginRequiredMixin, DetailView):
    model = Invoice
    template_name = 'projects/invoice_detail.html'
    context_object_name = 'invoice'

    def get_queryset(self):
        return accessible_invoices_for(self.request.user)


class InvoiceCreateView(ManagerRequiredMixin, View):
    template_name = 'projects/invoice_form.html'

    def get(self, request):
        initial = {
            'issue_date': timezone.localdate(),
            'due_date': timezone.localdate() + timezone.timedelta(days=14),
        }
        project_id = request.GET.get('project')
        if project_id:
            proj = Project.objects.filter(pk=project_id).first()
            if proj:
                initial['project'] = proj
                initial['client'] = proj.client
        form = InvoiceForm(initial=initial)
        formset = InvoiceItemFormSet()
        return render(request, self.template_name, {'form': form, 'formset': formset, 'is_create': True})

    def post(self, request):
        form = InvoiceForm(request.POST)
        formset = InvoiceItemFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                invoice = form.save(commit=False)
                invoice.created_by = request.user
                invoice.save()
                formset.instance = invoice
                formset.save()
            messages.success(request, f'Invoice {invoice.invoice_number} created.')
            return redirect('projects:invoice_detail', pk=invoice.pk)
        return render(request, self.template_name, {'form': form, 'formset': formset, 'is_create': True})


class InvoiceUpdateView(ManagerRequiredMixin, View):
    template_name = 'projects/invoice_form.html'

    def get(self, request, pk):
        invoice = get_object_or_404(accessible_invoices_for(request.user), pk=pk)
        form = InvoiceForm(instance=invoice)
        formset = InvoiceItemFormSet(instance=invoice)
        return render(
            request,
            self.template_name,
            {'form': form, 'formset': formset, 'invoice': invoice, 'is_create': False},
        )

    def post(self, request, pk):
        invoice = get_object_or_404(accessible_invoices_for(request.user), pk=pk)
        form = InvoiceForm(request.POST, instance=invoice)
        formset = InvoiceItemFormSet(request.POST, instance=invoice)
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                form.save()
                formset.save()
            messages.success(request, f'Invoice {invoice.invoice_number} updated.')
            return redirect('projects:invoice_detail', pk=invoice.pk)
        return render(
            request,
            self.template_name,
            {'form': form, 'formset': formset, 'invoice': invoice, 'is_create': False},
        )


class InvoiceStatusUpdateView(ManagerRequiredMixin, View):
    def post(self, request, pk):
        invoice = get_object_or_404(accessible_invoices_for(request.user), pk=pk)
        new_status = request.POST.get('status')
        valid_statuses = {choice[0] for choice in Invoice.STATUS_CHOICES}
        if new_status in valid_statuses:
            invoice.status = new_status
            invoice.save()
            messages.success(request, f'Invoice {invoice.invoice_number} marked as {invoice.get_status_display()}.')
        else:
            messages.error(request, 'Invalid invoice status.')
        return redirect('projects:invoice_detail', pk=invoice.pk)


class InvoicePDFView(LoginRequiredMixin, View):
    def get(self, request, pk):
        invoice = get_object_or_404(accessible_invoices_for(request.user), pk=pk)
        pdf_buffer = generate_invoice_pdf(invoice)
        response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{invoice.invoice_number}.pdf"'
        return response


class ReportsView(LoginRequiredMixin, TemplateView):
    template_name = 'projects/reports.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        projects = list(accessible_projects_for(user))
        tasks = accessible_tasks_for(user)
        entries = accessible_time_entries_for(user)
        invoices = list(accessible_invoices_for(user))

        total_hours = entries.aggregate(total=Sum('hours'))['total'] or Decimal('0.00')
        billable_hours = entries.filter(billable=True).aggregate(total=Sum('hours'))['total'] or Decimal('0.00')
        non_billable_hours = total_hours - billable_hours

        total_budget = sum((p.budget for p in projects), Decimal('0.00'))
        total_invoiced = sum(
            (inv.total_amount for inv in invoices if inv.status != Invoice.STATUS_CANCELLED),
            Decimal('0.00'),
        )
        total_paid = sum(
            (inv.total_amount for inv in invoices if inv.status == Invoice.STATUS_PAID),
            Decimal('0.00'),
        )

        ctx.update(
            {
                'projects_summary': projects,
                'total_hours': total_hours,
                'billable_hours': billable_hours,
                'non_billable_hours': non_billable_hours,
                'total_budget': total_budget,
                'total_invoiced': total_invoiced,
                'total_paid': total_paid,
                'task_stats': {
                    'total': tasks.count(),
                    'todo': tasks.filter(status=Task.STATUS_TODO).count(),
                    'in_progress': tasks.filter(status=Task.STATUS_IN_PROGRESS).count(),
                    'review': tasks.filter(status=Task.STATUS_REVIEW).count(),
                    'done': tasks.filter(status=Task.STATUS_DONE).count(),
                },
            }
        )
        return ctx


class ReportsExportCSVView(LoginRequiredMixin, View):
    def get(self, request):
        projects = accessible_projects_for(request.user)
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="portal_project_report.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                'Code',
                'Project Name',
                'Client',
                'Status',
                'Priority',
                'Progress (%)',
                'Hours Logged',
                'Budget',
                'Total Invoiced',
                'Total Paid',
            ]
        )
        for p in projects:
            writer.writerow(
                [
                    p.code,
                    p.name,
                    p.client.get_full_name() or p.client.username,
                    p.get_status_display(),
                    p.get_priority_display(),
                    p.progress_percentage,
                    p.total_hours_logged,
                    p.budget,
                    p.total_invoiced,
                    p.total_paid,
                ]
            )
        return response
