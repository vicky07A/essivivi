from django.db import transaction
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice

from .models import Agent, Client, User


def create_account(
    *,
    username,
    password,
    role,
    email="",
    first_name="",
    last_name="",
    matricule="",
    raison_sociale="",
    telephone="",
    adresse="",
    backup_codes=10,
):
    """Create a user, its business profile, a TOTP device and backup codes."""

    with transaction.atomic():
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            first_name=first_name,
            last_name=last_name,
            role=role,
        )

        if role == User.Role.CLIENT:
            Client.objects.create(
                user=user,
                raison_sociale=raison_sociale or username,
                telephone=telephone,
                adresse=adresse,
            )
        elif role == User.Role.AGENT:
            Agent.objects.create(user=user, matricule=matricule or username)

        device = TOTPDevice.objects.create(
            user=user,
            name="default",
            confirmed=True,
        )
        static_device = StaticDevice.objects.create(
            user=user,
            name="secours",
            confirmed=True,
        )
        codes = [
            static_device.token_set.create(token=StaticToken.random_token()).token
            for _ in range(max(0, backup_codes))
        ]

    return user, device, codes
