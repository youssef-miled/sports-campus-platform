"""PRESENTATION LAYER: talks to the user, calls AuthenticationService only."""
from django.contrib import messages
from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from sports_campus.enums import SkillLevel, SportType
from sports_campus.errors import BusinessError

from .models import Role
from .services import AuthenticationService

HOME_BY_ROLE = {
    Role.PLAYER: "booking:slots",
    Role.ADMINISTRATOR: "administration:dashboard",
    Role.FB_STAFF: "fnb:staff_orders",
}
BACKEND = "django.contrib.auth.backends.ModelBackend"


def home(request):
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    return redirect(HOME_BY_ROLE.get(request.user.role, "accounts:login"))


def login_view(request):
    if request.method == "POST":
        try:
            user = AuthenticationService.authenticate(request.POST.get("email"), request.POST.get("password"))
        except BusinessError as error:
            messages.error(request, str(error))
        else:
            login(request, user, backend=BACKEND)          # createSession(user)
            return redirect("accounts:home")
    return render(request, "accounts/login.html")


@require_POST
def logout_view(request):
    logout(request)
    return redirect("accounts:login")


def register_view(request):
    if request.method == "POST":
        try:
            AuthenticationService.register_player(
                request.POST.get("name"), request.POST.get("email"), request.POST.get("phone"),
                request.POST.get("password"), request.POST.getlist("sports"), request.POST.get("skill_level"))
        except BusinessError as error:
            messages.error(request, str(error))
        else:
            messages.success(request, "Account created. You can log in now.")
            return redirect("accounts:login")
    return render(request, "accounts/register.html",
                  {"sports": SportType.choices, "skills": SkillLevel.choices})
