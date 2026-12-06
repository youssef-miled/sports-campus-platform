"""PERSISTENCE + DOMAIN: Court, TimeSlot, Booking (Facility booking part of the class diagram)."""
import uuid
from datetime import datetime, timedelta

from django.db import models
from django.db.models import Q

from sports_campus.enums import BookingStatus, SportType

from .pricing import strategy_for


class Court(models.Model):
    name = models.CharField(max_length=60, unique=True)
    sport = models.CharField(max_length=10, choices=SportType.choices)
    price_per_hour = models.FloatField()
    is_active = models.BooleanField(default=True)

    def calculate_rental_price(self, slot) -> float:
        return strategy_for(slot).compute_price(self, slot)       # Strategy pattern

    def __str__(self):
        return self.name


class TimeSlot(models.Model):
    court = models.ForeignKey(Court, on_delete=models.CASCADE, related_name="slots")   # Court "offers" slots
    date = models.DateField()
    start_time = models.TimeField()
    duration_minutes = models.PositiveIntegerField()

    class Meta:
        ordering = ["date", "start_time"]
        constraints = [models.UniqueConstraint(fields=["court", "date", "start_time"],
                                               name="unique_slot_per_court")]

    def start_datetime(self) -> datetime:
        return datetime.combine(self.date, self.start_time)

    def end_datetime(self) -> datetime:
        return self.start_datetime() + timedelta(minutes=self.duration_minutes)

    def overlaps(self, other: "TimeSlot") -> bool:
        if self.court_id != other.court_id:
            return False
        return self.start_datetime() < other.end_datetime() and other.start_datetime() < self.end_datetime()

    def is_available(self) -> bool:
        if not self.court.is_active or self.start_datetime() <= datetime.now():
            return False
        taken = Booking.objects.filter(status=BookingStatus.CONFIRMED, slot__court_id=self.court_id,
                                       slot__date=self.date).select_related("slot")
        return not any(b.slot.overlaps(self) for b in taken)

    def __str__(self):
        return f"{self.court} {self.date} {self.start_time:%H:%M}"


class Booking(models.Model):
    reference = models.CharField(max_length=8, unique=True, blank=True)
    status = models.CharField(max_length=10, choices=BookingStatus.choices, default=BookingStatus.CONFIRMED)
    player = models.ForeignKey("accounts.Player", on_delete=models.CASCADE, related_name="bookings")
    slot = models.ForeignKey(TimeSlot, on_delete=models.PROTECT, related_name="bookings")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["slot"], condition=Q(status=BookingStatus.CONFIRMED),
            name="one_confirmed_booking_per_slot")]            # {at most one CONFIRMED booking per TimeSlot}

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = uuid.uuid4().hex[:8].upper()
        super().save(*args, **kwargs)

    @property
    def total_price_tnd(self) -> float:
        """Derived attribute (/totalPriceTnd): calculated, never stored."""
        return self.slot.court.calculate_rental_price(self.slot)

    def cancel(self) -> None:
        if self.status != BookingStatus.CANCELLED:
            self.status = BookingStatus.CANCELLED
            self.save(update_fields=["status"])

    def conflicts_with(self, slot: TimeSlot) -> bool:
        return self.status == BookingStatus.CONFIRMED and self.slot.overlaps(slot)

    def __str__(self):
        return f"{self.reference} {self.slot}"
