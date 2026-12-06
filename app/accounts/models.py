"""PERSISTENCE + DOMAIN: User and its three children (generalization {complete, disjoint})."""
from django.contrib.auth.models import AbstractUser
from django.db import models

from sports_campus.enums import SkillLevel, SportType


class Role(models.TextChoices):
    PLAYER = "PLAYER", "Player"
    ADMINISTRATOR = "ADMINISTRATOR", "Administrator"
    FB_STAFF = "FB_STAFF", "F&B staff"


class User(AbstractUser):
    """The abstract 'User' of the class diagram. Never created directly:
    only Player, Administrator or FBStaff are. The password is stored hashed (NFR2)."""
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, blank=True)

    def get_initials(self) -> str:
        return "".join(word[0].upper() for word in self.name.split())

    def get_permissions(self) -> list[str]:
        return []

    @classmethod
    def find_by_email(cls, email: str):
        return cls.objects.filter(email__iexact=email.strip()).first()

    def __str__(self):
        return self.name or self.username


class Player(User):
    sports = models.CharField(max_length=60, default=SportType.PADEL)   # comma separated, at least one
    skill_level = models.CharField(max_length=15, choices=SkillLevel.choices, default=SkillLevel.BEGINNER)
    rating = models.FloatField(default=0.0)
    matches_played = models.PositiveIntegerField(default=0)

    def save(self, *args, **kwargs):
        self.role = Role.PLAYER
        super().save(*args, **kwargs)

    def get_sports(self) -> list[str]:
        return [s for s in self.sports.split(",") if s]

    def get_primary_sport(self) -> str:
        return self.get_sports()[0]

    def get_permissions(self) -> list[str]:
        return ["book_court", "cancel_own_booking", "join_lobby", "order_food"]


class Administrator(User):
    department = models.CharField(max_length=60, blank=True)
    access_level = models.PositiveSmallIntegerField(default=1)

    def save(self, *args, **kwargs):
        self.role = Role.ADMINISTRATOR
        super().save(*args, **kwargs)

    def get_permissions(self) -> list[str]:
        return ["manage_courts", "view_reports", "write_maintenance_log"]


class FBStaff(User):
    employee_id = models.CharField(max_length=20, blank=True)

    def save(self, *args, **kwargs):
        self.role = Role.FB_STAFF
        super().save(*args, **kwargs)

    def get_permissions(self) -> list[str]:
        return ["update_order_status", "manage_menu"]
