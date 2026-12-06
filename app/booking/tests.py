from datetime import date, time, timedelta

from django.test import TestCase
from django.urls import reverse

from sports_campus.errors import BusinessError
from sports_campus.factories import make_court, make_player, make_slot

from .models import Booking, TimeSlot
from .pricing import OffPeakPricing, PeakPricing, strategy_for
from .services import BookingService


class PricingStrategyTests(TestCase):
    def setUp(self):
        self.court = make_court(price=60.0)

    def test_peak_hours_use_peak_strategy(self):
        slot = make_slot(self.court, hour=18)
        self.assertIsInstance(strategy_for(slot), PeakPricing)
        self.assertEqual(self.court.calculate_rental_price(slot), 75.0)

    def test_off_peak_hours_use_off_peak_strategy(self):
        slot = make_slot(self.court, hour=10)
        self.assertIsInstance(strategy_for(slot), OffPeakPricing)
        self.assertEqual(self.court.calculate_rental_price(slot), 51.0)

    def test_price_depends_on_duration(self):
        slot = make_slot(self.court, hour=18, duration=90)
        self.assertEqual(self.court.calculate_rental_price(slot), 112.5)


class BookingServiceTests(TestCase):
    def setUp(self):
        self.player = make_player("a@mail.com")
        self.other = make_player("b@mail.com")
        self.court = make_court()
        self.slot = make_slot(self.court, hour=18)

    def test_book_free_slot(self):
        booking = BookingService.book(self.player, self.slot.pk)
        self.assertEqual(booking.status, "CONFIRMED")
        self.assertEqual(booking.total_price_tnd, 75.0)
        self.assertFalse(TimeSlot.objects.get(pk=self.slot.pk).is_available())

    def test_double_booking_refused(self):
        BookingService.book(self.player, self.slot.pk)
        with self.assertRaises(BusinessError):
            BookingService.book(self.other, self.slot.pk)

    def test_overlapping_slot_refused(self):
        BookingService.book(self.player, self.slot.pk)
        overlapping = make_slot(self.court, hour=18, minute=30)
        with self.assertRaises(BusinessError):
            BookingService.book(self.other, overlapping.pk)

    def test_other_court_not_affected(self):
        BookingService.book(self.player, self.slot.pk)
        other_slot = make_slot(make_court("Padel 2"), hour=18)
        BookingService.book(self.other, other_slot.pk)

    def test_cancel_frees_slot_and_allows_rebook(self):
        booking = BookingService.book(self.player, self.slot.pk)
        BookingService.cancel(self.player, booking.reference)
        BookingService.book(self.other, self.slot.pk)

    def test_cannot_cancel_someone_elses_booking(self):
        booking = BookingService.book(self.player, self.slot.pk)
        with self.assertRaises(BusinessError):
            BookingService.cancel(self.other, booking.reference)

    def test_inactive_court_not_bookable(self):
        self.court.is_active = False
        self.court.save()
        with self.assertRaises(BusinessError):
            BookingService.book(self.player, self.slot.pk)

    def test_past_slot_not_bookable(self):
        past = make_slot(self.court, days=-1, hour=18)
        with self.assertRaises(BusinessError):
            BookingService.book(self.player, past.pk)

    def test_database_blocks_two_confirmed_bookings(self):
        from django.db import IntegrityError, transaction
        Booking.objects.create(player=self.player, slot=self.slot)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Booking.objects.create(player=self.other, slot=self.slot)

    def test_available_slots_listing(self):
        BookingService.book(self.player, self.slot.pk)
        free = make_slot(self.court, hour=20)
        rows = BookingService.available_slots(self.court.pk, self.slot.date)
        flags = {r["slot"].pk: r["available"] for r in rows}
        self.assertEqual(flags, {self.slot.pk: False, free.pk: True})


class BookingViewTests(TestCase):
    def test_full_flow_through_the_pages(self):
        player = make_player("a@mail.com")
        slot = make_slot(make_court(), hour=18)
        self.client.force_login(player)
        page = self.client.get(reverse("booking:slots"), {"court": slot.court_id, "date": slot.date.isoformat()})
        self.assertContains(page, "75.000")
        self.client.post(reverse("booking:book", args=[slot.pk]))
        mine = self.client.get(reverse("booking:my_bookings"))
        self.assertContains(mine, "Padel 1")
        reference = Booking.objects.get().reference
        self.client.post(reverse("booking:cancel", args=[reference]))
        self.assertEqual(Booking.objects.get().status, "CANCELLED")
