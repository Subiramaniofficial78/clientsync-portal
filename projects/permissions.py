from django.db.models import Q

from .models import Document, Invoice, Milestone, Project, ProjectMessage, Task, TimeEntry, UserProfile


def get_user_role(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return UserProfile.ROLE_ADMIN
    profile = getattr(user, 'profile', None)
    if profile:
        return profile.role
    return UserProfile.ROLE_CLIENT


def is_manager_or_admin(user):
    return get_user_role(user) in {UserProfile.ROLE_ADMIN, UserProfile.ROLE_MANAGER}


def is_staff_member(user):
    return get_user_role(user) in {
        UserProfile.ROLE_ADMIN,
        UserProfile.ROLE_MANAGER,
        UserProfile.ROLE_TEAM,
    }


def accessible_projects_for(user):
    """Return projects the given user is allowed to view."""
    qs = Project.objects.select_related('client', 'manager').prefetch_related('team_members', 'milestones', 'tasks')
    if not user.is_authenticated:
        return qs.none()
    if is_manager_or_admin(user):
        return qs
    return qs.filter(
        Q(client=user) | Q(manager=user) | Q(team_members=user)
    ).distinct()


def accessible_tasks_for(user):
    projects = accessible_projects_for(user)
    return Task.objects.select_related('project', 'milestone', 'assigned_to', 'created_by').filter(
        project__in=projects
    )


def accessible_milestones_for(user):
    projects = accessible_projects_for(user)
    return Milestone.objects.select_related('project').filter(project__in=projects)


def accessible_documents_for(user):
    projects = accessible_projects_for(user)
    qs = Document.objects.select_related('project', 'uploaded_by').filter(project__in=projects)
    if not is_staff_member(user):
        qs = qs.filter(Q(shared_with_client=True) | Q(uploaded_by=user))
    return qs


def accessible_messages_for(user):
    projects = accessible_projects_for(user)
    qs = ProjectMessage.objects.select_related('project', 'sender', 'parent').filter(project__in=projects)
    if not is_staff_member(user):
        qs = qs.filter(is_internal=False)
    return qs


def accessible_time_entries_for(user):
    projects = accessible_projects_for(user)
    return TimeEntry.objects.select_related('project', 'task', 'user').filter(project__in=projects)


def accessible_invoices_for(user):
    projects = accessible_projects_for(user)
    qs = Invoice.objects.select_related('project', 'client').prefetch_related('items').filter(project__in=projects)
    if not is_staff_member(user):
        qs = qs.filter(client=user).exclude(status=Invoice.STATUS_DRAFT)
    return qs
