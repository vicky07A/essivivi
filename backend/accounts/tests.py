import time

from django.core.cache import cache
from django_otp.oath import totp
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User


class TwoFactorAuthTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.password = "MotDePasse!2026"
        self.user = User.objects.create_user(
            username="client1",
            password=self.password,
            role=User.Role.CLIENT,
        )
        self.device = TOTPDevice.objects.create(
            user=self.user,
            name="default",
            confirmed=True,
        )
        self.static_device = StaticDevice.objects.create(
            user=self.user,
            name="secours",
            confirmed=True,
        )
        self.backup = self.static_device.token_set.create(
            token=StaticToken.random_token()
        )

    def _challenge(self):
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": self.user.username, "password": self.password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        return response.data["challenge"]

    def test_login_rejects_bad_password(self):
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": self.user.username, "password": "mauvais"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_returns_challenge_without_tokens(self):
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": self.user.username, "password": self.password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("challenge", response.data)
        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    def test_login_requires_totp_enrollment(self):
        other = User.objects.create_user(
            username="sans2fa",
            password=self.password,
            role=User.Role.RESPONSABLE,
        )
        response = self.client.post(
            "/api/v1/auth/login/",
            {"username": other.username, "password": self.password},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_verify_with_totp_returns_tokens(self):
        challenge = self._challenge()
        token = totp(
            self.device.bin_key,
            self.device.step,
            self.device.t0,
            self.device.digits,
        )
        response = self.client.post(
            "/api/v1/auth/verify-otp/",
            {"challenge": challenge, "otp": f"{token:06d}"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_replayed_totp_code_is_rejected(self):
        challenge = self._challenge()
        token = totp(
            self.device.bin_key,
            self.device.step,
            self.device.t0,
            self.device.digits,
        )
        payload = {"challenge": challenge, "otp": f"{token:06d}"}
        first = self.client.post(
            "/api/v1/auth/verify-otp/", payload, format="json"
        )
        self.assertEqual(first.status_code, status.HTTP_200_OK)

        challenge2 = self._challenge()
        second = self.client.post(
            "/api/v1/auth/verify-otp/",
            {"challenge": challenge2, "otp": f"{token:06d}"},
            format="json",
        )
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)

    def test_challenge_is_single_use(self):
        challenge = self._challenge()
        token = self.backup.token
        first = self.client.post(
            "/api/v1/auth/verify-otp/",
            {"challenge": challenge, "otp": token},
            format="json",
        )
        self.assertEqual(first.status_code, status.HTTP_200_OK)

        second = self.client.post(
            "/api/v1/auth/verify-otp/",
            {"challenge": challenge, "otp": token},
            format="json",
        )
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)

    def test_backup_code_cannot_be_reused(self):
        challenge = self._challenge()
        token = self.backup.token
        first = self.client.post(
            "/api/v1/auth/verify-otp/",
            {"challenge": challenge, "otp": token},
            format="json",
        )
        self.assertEqual(first.status_code, status.HTTP_200_OK)

        challenge2 = self._challenge()
        second = self.client.post(
            "/api/v1/auth/verify-otp/",
            {"challenge": challenge2, "otp": token},
            format="json",
        )
        self.assertEqual(second.status_code, status.HTTP_400_BAD_REQUEST)

    def test_logout_blacklists_refresh_token(self):
        challenge = self._challenge()
        response = self.client.post(
            "/api/v1/auth/verify-otp/",
            {"challenge": challenge, "otp": self.backup.token},
            format="json",
        )
        access = response.data["access"]
        refresh = response.data["refresh"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        logout = self.client.post(
            "/api/v1/auth/logout/", {"refresh": refresh}, format="json"
        )
        self.assertEqual(logout.status_code, status.HTTP_205_RESET_CONTENT)

        revoked = self.client.post(
            "/api/v1/auth/refresh/", {"refresh": refresh}, format="json"
        )
        self.assertEqual(revoked.status_code, status.HTTP_401_UNAUTHORIZED)
