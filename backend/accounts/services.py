"""Two-factor authentication service.

The password step only issues a short-lived, single-use challenge. Business
tokens are emitted only after a valid TOTP (or backup) code has been verified.
"""

import uuid

from django.conf import settings
from django.contrib.auth import authenticate
from django.core import signing
from django.core.cache import cache
from django_otp.plugins.otp_static.models import StaticDevice
from django_otp.plugins.otp_totp.models import TOTPDevice

from .models import User

CHALLENGE_SALT = "essivivi.2fa.challenge"
CHALLENGE_CACHE_PREFIX = "2fa:challenge:"
THROTTLE_CACHE_PREFIX = "2fa:throttle:"


class TwoFactorError(Exception):
    """Base class for 2FA failures mapped to HTTP errors by the views."""


class InvalidCredentials(TwoFactorError):
    pass


class AccountDisabled(TwoFactorError):
    pass


class NotEnrolled(TwoFactorError):
    pass


class ChallengeExpired(TwoFactorError):
    pass


class InvalidOTP(TwoFactorError):
    pass


class TooManyAttempts(TwoFactorError):
    pass


def _throttle_key(scope: str, identifier: str) -> str:
    return f"{THROTTLE_CACHE_PREFIX}{scope}:{identifier}"


def _is_throttled(scope: str, identifier: str) -> bool:
    return cache.get(_throttle_key(scope, identifier), 0) >= settings.OTP_LOGIN_MAX_ATTEMPTS


def _record_failure(scope: str, identifier: str) -> None:
    key = _throttle_key(scope, identifier)
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, settings.OTP_CHALLENGE_TTL)


def _reset_failures(scope: str, identifier: str) -> None:
    cache.delete(_throttle_key(scope, identifier))


def is_throttled(scope: str, identifier: str) -> bool:
    return _is_throttled(scope, identifier)


def register_failure(scope: str, identifier: str) -> None:
    _record_failure(scope, identifier)


def clear_failures(scope: str, identifier: str) -> None:
    _reset_failures(scope, identifier)


def verify_user_otp(user: User, otp: str) -> bool:
    """Return True if ``otp`` is a valid TOTP or unused backup code."""

    verified = any(
        device.verify_token(otp)
        for device in TOTPDevice.objects.filter(user=user, confirmed=True)
    )
    if not verified:
        verified = any(
            device.verify_token(otp)
            for device in StaticDevice.objects.filter(user=user, confirmed=True)
        )
    return verified


def start_login(username: str, password: str, request=None) -> tuple[str, int]:
    """Validate the password and issue a one-time 2FA challenge."""

    if _is_throttled("login", username):
        raise TooManyAttempts

    user = authenticate(request=request, username=username, password=password)
    if user is None:
        _record_failure("login", username)
        raise InvalidCredentials

    if not user.is_active:
        raise AccountDisabled

    if not TOTPDevice.objects.filter(user=user, confirmed=True).exists():
        raise NotEnrolled

    nonce = uuid.uuid4().hex
    challenge = signing.dumps({"uid": user.pk, "nonce": nonce}, salt=CHALLENGE_SALT)
    cache.set(
        f"{CHALLENGE_CACHE_PREFIX}{nonce}",
        user.pk,
        settings.OTP_CHALLENGE_TTL,
    )
    _reset_failures("login", username)
    return challenge, settings.OTP_CHALLENGE_TTL


def complete_login(challenge: str, otp: str) -> User:
    """Verify a challenge and OTP code, consuming the challenge on success."""

    try:
        data = signing.loads(
            challenge,
            salt=CHALLENGE_SALT,
            max_age=settings.OTP_CHALLENGE_TTL,
        )
    except (signing.SignatureExpired, signing.BadSignature):
        raise ChallengeExpired

    uid = data.get("uid")
    nonce = data.get("nonce")
    cache_key = f"{CHALLENGE_CACHE_PREFIX}{nonce}"
    if not nonce or cache.get(cache_key) != uid:
        raise ChallengeExpired

    identifier = str(uid)
    if _is_throttled("otp", identifier):
        raise TooManyAttempts

    user = User.objects.filter(pk=uid, is_active=True).first()
    if user is None:
        raise ChallengeExpired

    verified = verify_user_otp(user, otp)

    if not verified:
        _record_failure("otp", identifier)
        raise InvalidOTP

    cache.delete(cache_key)
    _reset_failures("otp", identifier)
    return user
