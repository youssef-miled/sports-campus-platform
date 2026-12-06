from .services import NotificationService


def unread_notifications(request):
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        return {"unread_count": NotificationService.unread_count(user)}
    return {"unread_count": 0}
