from .models import UserProfile


def portal_context(request):
    """Provide user profile and role helpers to all templates."""
    profile = None
    is_staff_role = False
    can_manage_projects = False
    if request.user.is_authenticated:
        profile, _ = UserProfile.objects.get_or_create(
            user=request.user,
            defaults={
                'role': (
                    UserProfile.ROLE_ADMIN
                    if request.user.is_superuser
                    else UserProfile.ROLE_CLIENT
                )
            },
        )
        is_staff_role = profile.is_staff_role
        can_manage_projects = profile.can_manage_projects
    return {
        'user_profile': profile,
        'is_staff_role': is_staff_role,
        'can_manage_projects': can_manage_projects,
    }
