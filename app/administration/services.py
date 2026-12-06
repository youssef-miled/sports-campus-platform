"""BUSINESS LAYER: the IAdministration interface. It uses IBooking, IOrdering and IAuthentication."""
from collections import defaultdict

from accounts.services import AuthenticationService
from booking.services import BookingService
from fnb_ordering.services import OrderService
from sports_campus.errors import BusinessError

from .models import MaintenanceLog, MaintenanceStatus


class AdministrationService:
    @staticmethod
    def revenue_report(user, start, end) -> dict:
        AuthenticationService.get_administrator(user)
        by_sport = defaultdict(float)
        for booking in BookingService.confirmed_bookings_between(start, end):
            by_sport[booking.slot.court.get_sport_display()] += booking.total_price_tnd
        bookings_total = round(sum(by_sport.values()), 3)
        fnb_total = round(sum(order.compute_total() for order in OrderService.orders_between(start, end)), 3)
        return {"by_sport": {sport: round(v, 3) for sport, v in sorted(by_sport.items())},
                "bookings_total": bookings_total, "fnb_total": fnb_total,
                "total": round(bookings_total + fnb_total, 3)}

    @staticmethod
    def peak_hours(user, start, end) -> list[dict]:
        """Utilization per start hour = booked slots / offered slots."""
        AuthenticationService.get_administrator(user)
        hours = defaultdict(lambda: {"total": 0, "booked": 0})
        for slot in BookingService.slots_between(start, end):
            hours[slot.start_time.hour]["total"] += 1
        for booking in BookingService.confirmed_bookings_between(start, end):
            hours[booking.slot.start_time.hour]["booked"] += 1
        busiest = max((h["booked"] for h in hours.values()), default=0)
        return [{"hour": f"{hour:02d}:00", "total": h["total"], "booked": h["booked"],
                 "utilization": round(100 * h["booked"] / h["total"]) if h["total"] else 0,
                 "is_peak": busiest > 0 and h["booked"] == busiest}
                for hour, h in sorted(hours.items())]

    @staticmethod
    def log_maintenance(user, court_id: int, description: str, close_court: bool = False) -> MaintenanceLog:
        admin = AuthenticationService.get_administrator(user)
        if not (description or "").strip():
            raise BusinessError("Describe the problem")
        court = next((c for c in BookingService.list_all_courts() if c.pk == court_id), None)
        if court is None:
            raise BusinessError("Court not found")
        log = MaintenanceLog.objects.create(court_id=court.pk, recorded_by=admin,
                                            description=description.strip())
        if close_court:
            BookingService.set_court_active(court.pk, False)
        return log

    @staticmethod
    def update_log_status(user, log_id: int, status: str) -> MaintenanceLog:
        AuthenticationService.get_administrator(user)
        log = MaintenanceLog.objects.filter(pk=log_id).first()
        if log is None or status not in MaintenanceStatus.values:
            raise BusinessError("Maintenance log not found")
        log.status = status
        log.save(update_fields=["status"])
        still_open = MaintenanceLog.objects.filter(court_id=log.court_id).exclude(status=MaintenanceStatus.DONE)
        if status == MaintenanceStatus.DONE and not still_open.exists():
            BookingService.set_court_active(log.court_id, True)      # reopen the court
        return log

    @staticmethod
    def list_logs(user) -> list[MaintenanceLog]:
        AuthenticationService.get_administrator(user)
        return list(MaintenanceLog.objects.select_related("court", "recorded_by"))

    @staticmethod
    def list_courts(user):
        AuthenticationService.get_administrator(user)
        return BookingService.list_all_courts()
