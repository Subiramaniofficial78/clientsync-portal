from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.forms import inlineformset_factory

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

User = get_user_model()


class BootstrapFormMixin:
    """Apply Bootstrap 5 CSS classes to all form fields consistently."""

    def _apply_bootstrap_classes(self):
        for field_name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault('class', 'form-check-input')
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault('class', 'form-select')
            elif isinstance(widget, forms.ClearableFileInput):
                widget.attrs.setdefault('class', 'form-control')
            else:
                widget.attrs.setdefault('class', 'form-control')


class PortalRegistrationForm(BootstrapFormMixin, UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    company = forms.CharField(max_length=150, required=False)
    role = forms.ChoiceField(
        choices=[
            (UserProfile.ROLE_CLIENT, 'Client'),
            (UserProfile.ROLE_TEAM, 'Team Member'),
            (UserProfile.ROLE_MANAGER, 'Project Manager'),
        ],
        initial=UserProfile.ROLE_CLIENT,
    )

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.role = self.cleaned_data['role']
            profile.company = self.cleaned_data.get('company', '')
            profile.save()
        return user


class ProfileUpdateForm(BootstrapFormMixin, forms.ModelForm):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=True)

    class Meta:
        model = UserProfile
        fields = ('company', 'job_title', 'phone', 'bio', 'avatar')
        widgets = {'bio': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.user:
            self.fields['first_name'].initial = self.user.first_name
            self.fields['last_name'].initial = self.user.last_name
            self.fields['email'].initial = self.user.email
        self._apply_bootstrap_classes()

    def save(self, commit=True):
        profile = super().save(commit=commit)
        if self.user and commit:
            self.user.first_name = self.cleaned_data['first_name']
            self.user.last_name = self.cleaned_data['last_name']
            self.user.email = self.cleaned_data['email']
            self.user.save()
        return profile


class ProjectForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Project
        fields = (
            'name',
            'description',
            'client',
            'manager',
            'team_members',
            'status',
            'priority',
            'start_date',
            'end_date',
            'budget',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'team_members': forms.SelectMultiple(attrs={'size': 5}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class ProjectTeamForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Project
        fields = ('manager', 'team_members')
        widgets = {
            'team_members': forms.SelectMultiple(attrs={'size': 7}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class MilestoneForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Milestone
        fields = ('title', 'description', 'due_date', 'status', 'completion_percentage', 'order')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class TaskForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Task
        fields = (
            'project',
            'milestone',
            'title',
            'description',
            'assigned_to',
            'status',
            'priority',
            'due_date',
            'estimated_hours',
        )
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        project = kwargs.pop('project', None)
        super().__init__(*args, **kwargs)
        if project is not None:
            self.fields['milestone'].queryset = Milestone.objects.filter(project=project)
        elif self.instance and self.instance.pk and self.instance.project_id:
            self.fields['milestone'].queryset = Milestone.objects.filter(project=self.instance.project)
        self._apply_bootstrap_classes()


class DocumentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Document
        fields = ('project', 'title', 'category', 'version', 'file', 'description', 'shared_with_client')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class ProjectMessageForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ProjectMessage
        fields = ('subject', 'body', 'attachment', 'is_internal')
        widgets = {
            'subject': forms.TextInput(attrs={'placeholder': 'Topic or subject (optional for replies)'}),
            'body': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Write a message to the project team or client...'}),
        }

    def __init__(self, *args, **kwargs):
        can_mark_internal = kwargs.pop('can_mark_internal', False)
        super().__init__(*args, **kwargs)
        if not can_mark_internal:
            self.fields.pop('is_internal', None)
        self._apply_bootstrap_classes()


class TimeEntryForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = TimeEntry
        fields = ('project', 'task', 'date', 'hours', 'description', 'billable')
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class InvoiceForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ('project', 'client', 'issue_date', 'due_date', 'status', 'tax_rate', 'notes')
        widgets = {
            'issue_date': forms.DateInput(attrs={'type': 'date'}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class InvoiceItemForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = InvoiceItem
        fields = ('description', 'quantity', 'unit_price')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


InvoiceItemFormSet = inlineformset_factory(
    Invoice,
    InvoiceItem,
    form=InvoiceItemForm,
    extra=2,
    can_delete=True,
)
