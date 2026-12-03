from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from accounts.provisioning import create_account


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

        user, device, codes = create_account(
            username=username,
            password=options["password"],
            role=options["role"],
            email=options["email"],
            first_name=options["first_name"],
            last_name=options["last_name"],
            matricule=options["matricule"],
            raison_sociale=options["raison_sociale"],
            telephone=options["telephone"],
            adresse=options["adresse"],
            backup_codes=options["backup_codes"],
        )

        self.stdout.write(
            self.style.SUCCESS(f"Compte « {username} » créé ({user.role}).")
        )
        self.stdout.write(f"URI TOTP : {device.config_url}")
        if codes:
            self.stdout.write("Codes de secours (à usage unique) :")
            for code in codes:
                self.stdout.write(f"  {code}")
