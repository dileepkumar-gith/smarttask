from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from tasks.models import Category


class AuthTests(TestCase):
    valid = {
        "full_name": "Test User", "username": "newuser", "email": "new@example.com",
        "password1": "Str0ng!Pass99", "password2": "Str0ng!Pass99",
    }

    def test_register_creates_user_and_default_categories(self):
        resp = self.client.post(reverse("register"), self.valid)
        self.assertRedirects(resp, reverse("login"))
        user = User.objects.get(username="newuser")
        self.assertEqual(user.first_name, "Test User")
        self.assertEqual(Category.objects.filter(user=user).count(), 6)

    def test_password_mismatch_rejected(self):
        data = {**self.valid, "password2": "different"}
        resp = self.client.post(reverse("register"), data)
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_duplicate_email_rejected(self):
        User.objects.create_user("other", "new@example.com", "Str0ng!Pass99")
        self.client.post(reverse("register"), self.valid)
        self.assertFalse(User.objects.filter(username="newuser").exists())

    def test_login_and_logout(self):
        User.objects.create_user("bob", "b@example.com", "Str0ng!Pass99")
        resp = self.client.post(reverse("login"), {"username": "bob", "password": "Str0ng!Pass99"})
        self.assertRedirects(resp, reverse("dashboard"))
        self.client.post(reverse("logout"))
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_dashboard_requires_login(self):
        resp = self.client.get(reverse("dashboard"))
        self.assertRedirects(resp, f"{reverse('login')}?next={reverse('dashboard')}")

    def test_password_is_hashed(self):
        user = User.objects.create_user("bob", "b@example.com", "Str0ng!Pass99")
        self.assertNotEqual(user.password, "Str0ng!Pass99")