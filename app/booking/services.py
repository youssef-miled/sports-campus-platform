"""BUSINESS LAYER: the IBooking interface of the component diagram."""
from datetime import datetime

from django.db import IntegrityError, transaction

from accounts.services import AuthenticationService
from sports_campus.enums import BookingStatus
from sports_campus.errors import BusinessError

from .models import Booking, Court, TimeSlot


class BookingService:
    # ----- reading -----
    @staticmethod
    def list_courts():
        return list(Court.objects.filter(is_active=True).order_by("name"))

    @staticmethod
    def list_all_courts():
        return list(Court.objects.order_by("name"))

    @staticmethod
    def available_slots(court_id: int, day) -> list[dict]:
        slots = TimeSlot.objects.filter(court_id=court_id, date=day).select_related("court")
        return [{"slot": s, "price": s.court.calculate_rental_price(s), "available": s.is_available()}
                for s in slots]

    @staticmethod
    def my_bookings(user) -> list[Booking]:
        player = AuthenticationService.get_player(user)
        return list(player.bookings.select_related("slot__court").order_by("-slot__date", "-slot__start_time"))

    @staticmethod
    def get_owned_booking(user, reference: str) -> Booking:
        """Used by matchmaking: a confirmed, future booking that belongs to this player."""
        player = AuthenticationService.get_player(user)
        booking = Booking.objects.select_related("slot__court").filter(reference=reference).first()
        if booking is None or booking.player_id != player.pk:
            raise BusinessError("Booking not found")
        if booking.status != BookingStatus.CONFIRMED or booking.slot.start_datetime() <= datetime.now():
            raise BusinessError("This booking is cancelled or already in the past")
        return booking

    # ----- use cases (sequence diagram 'Book a slot') -----
    @staticmethod
    @transaction.atomic
    def book(user, slot_id: int) -> Booking:
        player = AuthenticationService.get_player(user)
        slot = TimeSlot.objects.select_for_update().select_related("court").filter(pk=slot_id).first()
        if slot is None:
            raise BusinessError("This time slot does not exist")
        if not slot.is_available():
            raise BusinessError("Slot already taken")
        try:
            with transaction.atomic():
                return Booking.objects.create(player=player, slot=slot)
        except IntegrityError:                    # the database refuses a second CONFIRMED booking
            raise BusinessError("Slot already taken")

    @staticmethod
    def cancel(user, reference: str) -> Booking:
        player = AuthenticationService.get_player(user)
        booking = Booking.objects.select_related("slot").filter(reference=reference).first()
        if booking is None:
            raise BusinessError("Booking not found")
        if booking.player_id != player.pk:
            raise BusinessError("You can only cancel your own bookings")
        if booking.slot.start_datetime() <= datetime.now():
            raise BusinessError("A past booking cannot be cancelled")
        booking.cancel()
        return booking

    # ----- used by administration -----
    @staticmethod
    def confirmed_bookings_between(start, end):
        return list(Booking.objects.filter(status=BookingStatus.CONFIRMED, slot__date__range=(start, end))
                    .select_related("slot__court"))

    @staticmethod
    def slots_between(start, end):
        return list(TimeSlot.objects.filter(date__range=(start, end)))

    @staticmethod
    def set_court_active(court_id: int, active: bool) -> Court:
        court = Court.objects.filter(pk=court_id).first()
        if court is None:
            raise BusinessError("Court not found")
        court.is_active = active
        court.save(update_fields=["is_active"])
        return court
