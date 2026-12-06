"""python manage.py seed_demo  ->  demo accounts, courts, slots for the next 7 days, a menu."""
from datetime import date, time, timedelta

from django.core.management.base import BaseCommand

from accounts.models import User
from administration.models import MaintenanceLog
from booking.models import Court, TimeSlot
from fnb_ordering.models import MenuItem
from sports_campus.factories import make_admin, make_court, make_player, make_staff


class Command(BaseCommand):
    help = "Create demo data (safe to run once)."

    def handle(self, *args, **options):
        if User.objects.exists():
            self.stdout.write("Data already exists, nothing done.")
            return
        admin = make_admin()
        make_staff()
        make_player("ali@campus.tn", "Ali Ben Salah", "PADEL,FOOTBALL", "BEGINNER")
        make_player("sara@campus.tn", "Sara Trabelsi", "PADEL", "INTERMEDIATE")
        make_player("omar@campus.tn", "Omar Jlassi", "PADEL", "ADVANCED")

        padel1 = make_court("Padel 1", "PADEL", 60.0)
        padel2 = make_court("Padel 2", "PADEL", 60.0)
        football = make_court("Football 1", "FOOTBALL", 120.0)
        for offset in range(0, 8):
            day = date.today() + timedelta(days=offset)
            for court in (padel1, padel2):
                for hour in (10, 16, 17, 18, 19, 20, 21):
                    TimeSlot.objects.create(court=court, date=day, start_time=time(hour, 0), duration_minutes=60)
            for hour, minute in ((10, 0), (16, 0), (17, 30), (19, 0), (20, 30)):
                TimeSlot.objects.create(court=football, date=day, start_time=time(hour, minute),
                                        duration_minutes=90)
        MaintenanceLog.objects.create(court=padel2, recorded_by=admin, description="Net replaced", status="DONE")

        for name, price, stock, category in [("Water 50cl", 1.0, 60, "DRINK"), ("Energy drink", 4.5, 30, "DRINK"),
                                             ("Protein bar", 5.0, 25, "SNACK"), ("Chicken sandwich", 9.5, 20, "MEAL"),
                                             ("Pasta bowl", 11.0, 15, "MEAL")]:
            MenuItem.objects.create(name=name, price_tnd=price, stock=stock, category=category)
        self.stdout.write(self.style.SUCCESS(
            "Demo data ready. Logins: admin@campus.tn / Admin1234, staff@campus.tn / Staff1234, "
            "ali@campus.tn, sara@campus.tn, omar@campus.tn / Player123"))
