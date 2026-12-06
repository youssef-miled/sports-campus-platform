"""BUSINESS LAYER: the IMatchmaking interface (it depends on IBooking and IAuthentication)."""
from datetime import datetime

from accounts.services import AuthenticationService
from booking.models import Booking
from booking.services import BookingService
from sports_campus.enums import BookingStatus, LobbyStatus, SkillLevel, SportType
from sports_campus.errors import BusinessError

from .models import MatchLobby

LEVELS = [value for value, _ in SkillLevel.choices]
MAX_MISSING_PLAYERS = {SportType.PADEL: 3, SportType.FOOTBALL: 9}


def _skill_gap(a: str, b: str) -> int:
    return abs(LEVELS.index(a) - LEVELS.index(b))


class MatchmakingService:
    @staticmethod
    def eligible_bookings(user) -> list[Booking]:
        """My confirmed future bookings that have no lobby yet."""
        return [b for b in BookingService.my_bookings(user)
                if b.status == BookingStatus.CONFIRMED and b.slot.start_datetime() > datetime.now()
                and not hasattr(b, "lobby")]

    @staticmethod
    def open_lobby(user, reference: str, required_players: int, skill_level: str) -> MatchLobby:
        booking = BookingService.get_owned_booking(user, reference)
        if hasattr(booking, "lobby"):
            raise BusinessError("This booking already has a lobby")
        if skill_level not in LEVELS:
            raise BusinessError("Choose a skill level")
        maximum = MAX_MISSING_PLAYERS[booking.slot.court.sport]
        if not 1 <= required_players <= maximum:
            raise BusinessError(f"Missing players must be between 1 and {maximum} for this sport")
        return MatchLobby.objects.create(booking=booking, required_players=required_players,
                                         skill_level=skill_level)

    @staticmethod
    def open_lobbies_for(user) -> list[dict]:
        """Lobbies suggested to this player: same sport, neighbouring skill level, not mine."""
        player = AuthenticationService.get_player(user)
        lobbies = (MatchLobby.objects.filter(status=LobbyStatus.OPEN, booking__status=BookingStatus.CONFIRMED,
                                             booking__slot__date__gte=datetime.now().date())
                   .exclude(booking__player=player)
                   .select_related("booking__slot__court", "booking__player"))
        result = []
        for lobby in lobbies:
            slot = lobby.booking.slot
            if (slot.court.sport in player.get_sports() and slot.start_datetime() > datetime.now()
                    and _skill_gap(player.skill_level, lobby.skill_level) <= 1):
                result.append({"lobby": lobby, "joined": lobby.players.filter(pk=player.pk).exists(),
                               "missing": lobby.required_players - lobby.players.count()})
        return result

    @staticmethod
    def my_lobbies(user) -> list[MatchLobby]:
        player = AuthenticationService.get_player(user)
        mine = MatchLobby.objects.filter(booking__player=player) | MatchLobby.objects.filter(players=player)
        return list(mine.distinct().select_related("booking__slot__court"))

    @staticmethod
    def join(user, lobby_id: int) -> MatchLobby:
        player = AuthenticationService.get_player(user)
        lobby = MatchLobby.objects.select_related("booking__slot__court").filter(pk=lobby_id).first()
        if lobby is None:
            raise BusinessError("Lobby not found")
        if lobby.booking.player_id == player.pk:
            raise BusinessError("You opened this lobby, you are already in the game")
        if lobby.booking.status != BookingStatus.CONFIRMED:
            raise BusinessError("The booking of this lobby was cancelled")
        if _skill_gap(player.skill_level, lobby.skill_level) > 1:
            raise BusinessError("Your skill level is too far from this lobby")
        lobby.join(player)
        return lobby

    @staticmethod
    def leave(user, lobby_id: int) -> MatchLobby:
        player = AuthenticationService.get_player(user)
        lobby = MatchLobby.objects.filter(pk=lobby_id).first()
        if lobby is None:
            raise BusinessError("Lobby not found")
        lobby.leave(player)
        return lobby
