from datetime import date, datetime, timedelta

from django.test import TestCase
from django.urls import reverse

from booking.services import BookingService
from fnb_ordering.models import MenuItem
from fnb_ordering.services import OrderService
from sports_campus.errors import BusinessError
from sports_campus.factories import make_admin, make_court, make_player, make_slot

from .services import AdministrationService

WINDOW = (date.today() - timedelta(days=1), date.today() + timedelta(days=10))


class AdministrationTests(TestCase):
    def setUp(self):
        self.admin = make_admin()
        self.player = make_player("a@mail.com")
        self.court = make_court(price=60.0)
        self.s18 = make_slot(self.court, hour=18)
        self.s19 = make_slot(self.court, hour=19)
        self.s10 = make_slot(self.court, hour=10)

    def test_revenue_adds_bookings_and_food(self):
        BookingService.book(self.player, self.s18.pk)          # 75
        BookingService.book(self.player, self.s10.pk)          # 51
        item = MenuItem.objects.create(name="Water", price_tnd=2.0, stock=10, category="DRINK")
        OrderService.place_order(self.player, {item.pk: 3}, datetime.now() + timedelta(hours=1))
        report = AdministrationService.revenue_report(self.admin, *WINDOW)
        self.assertEqual(report["bookings_total"], 126.0)
        self.assertEqual(report["fnb_total"], 6.0)
        self.assertEqual(report["total"], 132.0)

    def test_cancelled_booking_not_counted(self):
        booking = BookingService.book(self.player, self.s18.pk)
        BookingService.cancel(self.player, booking.reference)
        self.assertEqual(AdministrationService.revenue_report(self.admin, *WINDOW)["bookings_total"], 0)

    def test_peak_hour_utilization(self):
        BookingService.book(self.player, self.s18.pk)
        rows = {r["hour"]: r for r in AdministrationService.peak_hours(self.admin, *WINDOW)}
        self.assertEqual(rows["18:00"]["utilization"], 100)
        self.assertTrue(rows["18:00"]["is_peak"])
        self.assertEqual(rows["19:00"]["utilization"], 0)
        self.assertFalse(rows["19:00"]["is_peak"])

    def test_maintenance_closes_and_reopens_court(self):
        log = AdministrationService.log_maintenance(self.admin, self.court.pk, "Broken net", close_court=True)
        self.court.refresh_from_db()
        self.assertFalse(self.court.is_active)
        with self.assertRaises(BusinessError):
            BookingService.book(self.player, self.s18.pk)
        AdministrationService.update_log_status(self.admin, log.pk, "DONE")
        self.court.refresh_from_db()
        self.assertTrue(self.court.is_active)
        BookingService.book(self.player, self.s18.pk)

    def test_only_administrators_allowed(self):
        with self.assertRaises(BusinessError):
            AdministrationService.revenue_report(self.player, *WINDOW)
        with self.assertRaises(BusinessError):
            AdministrationService.log_maintenance(self.admin, self.court.pk, "   ")

    def test_pages(self):
        BookingService.book(self.player, self.s18.pk)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("administration:dashboard")), "Peak hour utilization")
        self.client.post(reverse("administration:maintenance"), {"court": self.court.pk, "description": "Lights"})
        self.assertContains(self.client.get(reverse("administration:maintenance")), "Lights")
