from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden


def role_required(*roles):
    """Only users with one of these roles can open the view."""
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                return HttpResponseForbidden("This page is not available for your role.")
            return view(request, *args, **kwargs)
        return login_required(wrapper)
    return decorator
