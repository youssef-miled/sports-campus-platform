from datetime import date, timedelta

from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import Role
from sports_campus.errors import BusinessError

from .models import MaintenanceStatus
from .services import AdministrationService


def _parse(text, default):
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError):
        return default


@role_required(Role.ADMINISTRATOR)
def dashboard(request):
    today = date.today()
    start = _parse(request.GET.get("start"), today - timedelta(days=30))
    end = _parse(request.GET.get("end"), today + timedelta(days=30))
    return render(request, "administration/dashboard.html", {
        "start": start, "end": end,
        "revenue": AdministrationService.revenue_report(request.user, start, end),
        "hours": AdministrationService.peak_hours(request.user, start, end),
    })


@role_required(Role.ADMINISTRATOR)
def maintenance(request):
    if request.method == "POST":
        try:
            AdministrationService.log_maintenance(
                request.user, int(request.POST.get("court") or 0), request.POST.get("description", ""),
                close_court=request.POST.get("close_court") == "on")
            messages.success(request, "Maintenance log recorded.")
        except BusinessError as error:
            messages.error(request, str(error))
        return redirect("administration:maintenance")
    return render(request, "administration/maintenance.html", {
        "logs": AdministrationService.list_logs(request.user),
        "courts": AdministrationService.list_courts(request.user),
        "statuses": MaintenanceStatus.choices,
    })


@role_required(Role.ADMINISTRATOR)
@require_POST
def update_status(request, log_id):
    try:
        AdministrationService.update_log_status(request.user, log_id, request.POST.get("status", ""))
        messages.success(request, "Status updated.")
    except BusinessError as error:
        messages.error(request, str(error))
    return redirect("administration:maintenance")
