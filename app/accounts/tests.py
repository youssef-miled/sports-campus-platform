from django.test import TestCase
from django.urls import reverse

from sports_campus.errors import BusinessError
from sports_campus.factories import make_admin, make_player

from .models import Player, User
from .services import AuthenticationService


class AuthenticationTests(TestCase):
    def test_register_player_hashes_password(self):
        p = AuthenticationService.register_player("Sara T", "sara@mail.com", "20", "Secret123", ["PADEL"], "BEGINNER")
        self.assertIsInstance(p, Player)
        self.assertNotEqual(p.password, "Secret123")          # NFR2: only the hash is stored
        self.assertEqual(p.role, "PLAYER")
        self.assertEqual(p.get_initials(), "ST")

    def test_weak_password_refused(self):
        with self.assertRaises(BusinessError):
            AuthenticationService.register_player("Sara", "s@mail.com", "", "abcdefgh", ["PADEL"], "BEGINNER")

    def test_duplicate_email_refused(self):
        make_player("a@mail.com")
        with self.assertRaises(BusinessError):
            AuthenticationService.register_player("A", "A@mail.com", "", "Secret123", ["PADEL"], "BEGINNER")

    def test_authenticate(self):
        make_player("a@mail.com")
        self.assertEqual(AuthenticationService.authenticate("a@mail.com", "Player123").email, "a@mail.com")
        with self.assertRaises(BusinessError):
            AuthenticationService.authenticate("a@mail.com", "wrong")
        with self.assertRaises(BusinessError):
            AuthenticationService.authenticate("nobody@mail.com", "Player123")

    def test_permissions_depend_on_role(self):
        admin = make_admin()
        self.assertIn("book_court", make_player().get_permissions())
        self.assertIn("view_reports", admin.get_permissions())
        self.assertEqual(User.find_by_email("ADMIN@campus.tn").pk, admin.pk)

    def test_login_redirects_by_role(self):
        make_player("a@mail.com")
        make_admin("b@mail.com")
        r = self.client.post(reverse("accounts:login"), {"email": "a@mail.com", "password": "Player123"})
        self.assertRedirects(r, reverse("accounts:home"), fetch_redirect_response=False)
        self.assertRedirects(self.client.get(reverse("accounts:home")), reverse("booking:slots"),
                             fetch_redirect_response=False)
        self.client.post(reverse("accounts:logout"))
        self.client.post(reverse("accounts:login"), {"email": "b@mail.com", "password": "Admin1234"})
        self.assertRedirects(self.client.get(reverse("accounts:home")), reverse("administration:dashboard"),
                             fetch_redirect_response=False)

    def test_wrong_role_is_forbidden(self):
        make_player("a@mail.com")
        self.client.post(reverse("accounts:login"), {"email": "a@mail.com", "password": "Player123"})
        self.assertEqual(self.client.get(reverse("administration:dashboard")).status_code, 403)
