from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def staff_required(view):
    @wraps(view)
    @login_required
    def inner(request, *a, **kw):
        if not request.user.is_staff_role:
            raise PermissionDenied
        return view(request, *a, **kw)
    return inner


def editor_required(view):
    @wraps(view)
    @login_required
    def inner(request, *a, **kw):
        if not request.user.can_edit:
            raise PermissionDenied
        return view(request, *a, **kw)
    return inner


def approver_required(view):
    @wraps(view)
    @login_required
    def inner(request, *a, **kw):
        if not request.user.can_approve:
            raise PermissionDenied
        return view(request, *a, **kw)
    return inner


def scope_station(qs, user, field="station"):
    """Pokhara/Bhairahawa see their own station; Kathmandu and Super Admin see all."""
    if user.sees_all_stations:
        return qs
    return qs.filter(**{field: user.station})
