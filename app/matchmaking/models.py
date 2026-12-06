"""PERSISTENCE + DOMAIN: MatchLobby (Booking ◆— 0..1 MatchLobby, Player 0..* joins 0..* MatchLobby)."""
from django.db import models

from sports_campus.enums import LobbyStatus, SkillLevel
from sports_campus.errors import BusinessError


class MatchLobby(models.Model):
    booking = models.OneToOneField("booking.Booking", on_delete=models.CASCADE, related_name="lobby")
    required_players = models.PositiveSmallIntegerField()          # how many players are still missing
    skill_level = models.CharField(max_length=15, choices=SkillLevel.choices)
    status = models.CharField(max_length=10, choices=LobbyStatus.choices, default=LobbyStatus.OPEN)
    players = models.ManyToManyField("accounts.Player", related_name="lobbies", blank=True)

    def is_full(self) -> bool:
        return self.players.count() >= self.required_players

    def join(self, player) -> None:
        if self.status != LobbyStatus.OPEN:
            raise BusinessError("This lobby is not open")
        if self.players.filter(pk=player.pk).exists():
            raise BusinessError("You already joined this lobby")
        self.players.add(player)
        if self.is_full():
            self.status = LobbyStatus.FULL
            self.save(update_fields=["status"])

    def leave(self, player) -> None:
        if not self.players.filter(pk=player.pk).exists():
            raise BusinessError("You are not in this lobby")
        self.players.remove(player)
        if self.status == LobbyStatus.FULL:
            self.status = LobbyStatus.OPEN
            self.save(update_fields=["status"])

    def __str__(self):
        return f"Lobby of {self.booking}"
