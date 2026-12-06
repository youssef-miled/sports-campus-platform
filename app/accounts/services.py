"""BUSINESS LAYER: the IAuthentication interface of the component diagram."""
from sports_campus.enums import SkillLevel, SportType
from sports_campus.errors import BusinessError

from .models import Administrator, Player, User


class AuthenticationService:
    @staticmethod
    def authenticate(email: str, password: str) -> User:
        """Sequence diagram 'Log in': findByEmail, then compare the password hash."""
        user = User.find_by_email(email or "")
        if user is None or not user.is_active or not user.check_password(password or ""):
            raise BusinessError("Invalid email or password")
        return user

    @staticmethod
    def register_player(name, email, phone, password, sports, skill_level) -> Player:
        name, email = (name or "").strip(), (email or "").strip().lower()
        if not name:
            raise BusinessError("Name is required")
        if "@" not in email or "." not in email:
            raise BusinessError("Enter a valid email")
        if User.find_by_email(email):
            raise BusinessError("This email is already registered")
        if len(password or "") < 8 or password.isalpha() or password.isdigit():
            raise BusinessError("Password must have at least 8 characters, with letters and digits")
        valid_sports = [s for s in sports if s in SportType.values]
        if not valid_sports:
            raise BusinessError("Choose at least one sport")
        if skill_level not in SkillLevel.values:
            raise BusinessError("Choose a skill level")
        return Player.objects.create_user(
            username=email, email=email, password=password, name=name, phone=phone or "",
            sports=",".join(valid_sports), skill_level=skill_level)

    @staticmethod
    def get_player(user) -> Player:
        try:
            return Player.objects.get(pk=user.pk)
        except Player.DoesNotExist:
            raise BusinessError("This action is only for players")

    @staticmethod
    def get_administrator(user) -> Administrator:
        try:
            return Administrator.objects.get(pk=user.pk)
        except Administrator.DoesNotExist:
            raise BusinessError("This action is only for administrators")
