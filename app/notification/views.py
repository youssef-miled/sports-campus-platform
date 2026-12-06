from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .services import NotificationService


@login_required
def notifications(request):
    items = NotificationService.list_for(request.user)
    NotificationService.mark_all_read(request.user)
    return render(request, "notification/list.html", {"items": items})
