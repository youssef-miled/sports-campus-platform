from django.test import TestCase
from django.urls import reverse

from booking.services import BookingService
from sports_campus.errors import BusinessError
from sports_campus.factories import make_court, make_player, make_slot

from .services import MatchmakingService


class MatchmakingTests(TestCase):
    def setUp(self):
        self.owner = make_player("owner@mail.com", skill="INTERMEDIATE")
        self.court = make_court()
        self.booking = BookingService.book(self.owner, make_slot(self.court, hour=18).pk)

    def _open(self, missing=2, level="INTERMEDIATE"):
        return MatchmakingService.open_lobby(self.owner, self.booking.reference, missing, level)

    def test_open_lobby(self):
        lobby = self._open()
        self.assertEqual(lobby.status, "OPEN")
        self.assertEqual(self.booking.lobby, lobby)

    def test_only_one_lobby_per_booking(self):
        self._open()
        with self.assertRaises(BusinessError):
            self._open()

    def test_missing_players_limit_for_padel(self):
        with self.assertRaises(BusinessError):
            self._open(missing=4)

    def test_join_until_full_then_leave(self):
        lobby = self._open(missing=2)
        p1, p2 = make_player("p1@mail.com", skill="BEGINNER"), make_player("p2@mail.com", skill="ADVANCED")
        MatchmakingService.join(p1, lobby.pk)
        self.assertEqual(lobby.players.count(), 1)
        MatchmakingService.join(p2, lobby.pk)
        lobby.refresh_from_db()
        self.assertEqual(lobby.status, "FULL")
        self.assertTrue(lobby.is_full())
        MatchmakingService.leave(p1, lobby.pk)
        lobby.refresh_from_db()
        self.assertEqual(lobby.status, "OPEN")

    def test_cannot_join_twice_or_own_lobby(self):
        lobby = self._open()
        p1 = make_player("p1@mail.com")
        MatchmakingService.join(p1, lobby.pk)
        with self.assertRaises(BusinessError):
            MatchmakingService.join(p1, lobby.pk)
        with self.assertRaises(BusinessError):
            MatchmakingService.join(self.owner, lobby.pk)

    def test_skill_gap_too_big(self):
        lobby = self._open(level="ADVANCED")
        beginner = make_player("b@mail.com", skill="BEGINNER")
        with self.assertRaises(BusinessError):
            MatchmakingService.join(beginner, lobby.pk)

    def test_suggestions_match_sport_and_level(self):
        self._open()
        match = make_player("m@mail.com", skill="BEGINNER")
        football_only = make_player("f@mail.com", sports="FOOTBALL")
        self.assertEqual(len(MatchmakingService.open_lobbies_for(match)), 1)
        self.assertEqual(MatchmakingService.open_lobbies_for(football_only), [])
        self.assertEqual(MatchmakingService.open_lobbies_for(self.owner), [])

    def test_cancelled_booking_closes_lobby_for_joining(self):
        lobby = self._open()
        BookingService.cancel(self.owner, self.booking.reference)
        with self.assertRaises(BusinessError):
            MatchmakingService.join(make_player("p@mail.com"), lobby.pk)

    def test_page_loads(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("matchmaking:lobbies")).status_code, 200)
