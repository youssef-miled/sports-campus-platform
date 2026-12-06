from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import Role
from sports_campus.enums import SkillLevel
from sports_campus.errors import BusinessError

from .services import MatchmakingService


@role_required(Role.PLAYER)
def lobbies(request):
    return render(request, "matchmaking/lobbies.html", {
        "suggested": MatchmakingService.open_lobbies_for(request.user),
        "mine": MatchmakingService.my_lobbies(request.user),
        "eligible": MatchmakingService.eligible_bookings(request.user),
        "skills": SkillLevel.choices,
    })


@role_required(Role.PLAYER)
@require_POST
def open_lobby(request):
    try:
        MatchmakingService.open_lobby(request.user, request.POST.get("reference", ""),
                                      int(request.POST.get("required_players") or 0),
                                      request.POST.get("skill_level", ""))
        messages.success(request, "Lobby opened. Other players can join now.")
    except BusinessError as error:
        messages.error(request, str(error))
    return redirect("matchmaking:lobbies")


@role_required(Role.PLAYER)
@require_POST
def join(request, lobby_id):
    try:
        lobby = MatchmakingService.join(request.user, lobby_id)
        messages.success(request, "You joined the game." + (" The lobby is now full." if lobby.status == "FULL" else ""))
    except BusinessError as error:
        messages.error(request, str(error))
    return redirect("matchmaking:lobbies")


@role_required(Role.PLAYER)
@require_POST
def leave(request, lobby_id):
    try:
        MatchmakingService.leave(request.user, lobby_id)
        messages.success(request, "You left the lobby.")
    except BusinessError as error:
        messages.error(request, str(error))
    return redirect("matchmaking:lobbies")
