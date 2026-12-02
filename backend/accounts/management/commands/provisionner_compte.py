from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.models import Agent, Client, User


class Command(BaseCommand):
    help = "Crée un compte, son profil, un appareil TOTP et des codes de secours."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument("--password", required=True)
        parser.add_argument(
            "--role",
            default=User.Role.RESPONSABLE,
            choices=User.Role.values,
        )
        parser.add_argument("--email", default="")
        parser.add_argument("--first-name", default="")
        parser.add_argument("--last-name", default="")
        parser.add_argument("--matricule", default="")
        parser.add_argument("--raison-sociale", default="")
        parser.add_argument("--telephone", default="")
        parser.add_argument("--adresse", default="")
        parser.add_argument("--backup-codes", type=int, default=10)

    def handle(self, *args, **options):
        username = options["username"]
        if User.objects.filter(username=username).exists():
            raise CommandError(f"Le compte « {username} » existe déjà.")

        role = options["role"]

        with transaction.atomic():
            user = User.objects.create_user(
                username=username,
                password=options["password"],
                email=options["email"],
                first_name=options["first_name"],
                last_name=options["last_name"],
                role=role,
            )

            if role == User.Role.CLIENT:
                Client.objects.create(
                    user=user,
                    raison_sociale=options["raison_sociale"] or username,
                    telephone=options["telephone"],
                    adresse=options["adresse"],
                )
            elif role == User.Role.AGENT:
                Agent.objects.create(
                    user=user,
                    matricule=options["matricule"] or username,
                )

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
                for _ in range(max(0, options["backup_codes"]))
            ]

        self.stdout.write(self.style.SUCCESS(f"Compte « {username} » créé ({role})."))
        self.stdout.write(f"URI TOTP : {device.config_url}")
        if codes:
            self.stdout.write("Codes de secours (à usage unique) :")
            for code in codes:
                self.stdout.write(f"  {code}")
