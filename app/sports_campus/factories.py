"""Small helpers that create objects. Used by the tests and by the demo-data command."""
from datetime import date, time, timedelta

from accounts.models import Administrator, FBStaff, Player
from booking.models import Court, TimeSlot


def make_player(email="ali@campus.tn", name="Ali Ben Salah", sports="PADEL", skill="BEGINNER") -> Player:
    return Player.objects.create_user(username=email, email=email, password="Player123", name=name,
                                      sports=sports, skill_level=skill)


def make_admin(email="admin@campus.tn", name="Campus Admin") -> Administrator:
    return Administrator.objects.create_user(username=email, email=email, password="Admin1234", name=name,
                                             department="Sports", access_level=2)


def make_staff(email="staff@campus.tn", name="Cafeteria Staff") -> FBStaff:
    return FBStaff.objects.create_user(username=email, email=email, password="Staff1234", name=name,
                                       employee_id="E-001")


def make_court(name="Padel 1", sport="PADEL", price=60.0) -> Court:
    return Court.objects.create(name=name, sport=sport, price_per_hour=price)


def make_slot(court, days=1, hour=18, minute=0, duration=60) -> TimeSlot:
    return TimeSlot.objects.create(court=court, date=date.today() + timedelta(days=days),
                                   start_time=time(hour, minute), duration_minutes=duration)
