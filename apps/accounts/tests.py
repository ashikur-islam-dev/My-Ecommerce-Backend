from django.urls import reverse
from rest_framework.test import APITestCase

from .models import User

PASSWORD = "Str0ng-test-pass!"


class AuthTests(APITestCase):
    def register(self, **changes):
        data = {"email": "Rahim@Example.com", "full_name": "Rahim", "password": PASSWORD}
        return self.client.post(reverse("register"), {**data, **changes})

    def test_register_login_and_refresh(self):
        response = self.register(is_staff=True)
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        user = User.objects.get()
        self.assertEqual((user.email, user.is_staff), ("rahim@example.com", False))

        login = self.client.post(reverse("login"), {"email": "RAHIM@example.com", "password": PASSWORD})
        self.assertEqual(login.status_code, 200)
        refresh = self.client.post(reverse("token-refresh"), {"refresh": login.data["refresh"]})
        self.assertIn("access", refresh.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        self.assertEqual(self.client.get(reverse("order-list")).status_code, 200)

    def test_bad_input_is_rejected(self):
        self.register()
        self.assertEqual(self.register(email="rahim@example.com").status_code, 400)
        self.assertEqual(self.register(email="b@example.com", password="123").status_code, 400)
        wrong = self.client.post(reverse("login"), {"email": "rahim@example.com", "password": "nope"})
        self.assertEqual(wrong.status_code, 401)

    def test_django_admin_can_add_a_user(self):
        self.client.force_login(User.objects.create_superuser("a@example.com", PASSWORD, full_name="A"))
        data = {"email": "n@example.com", "full_name": "N", "password1": PASSWORD,
                "password2": PASSWORD, "usable_password": "true"}
        self.assertEqual(self.client.post(reverse("admin:accounts_user_add"), data).status_code, 302)
