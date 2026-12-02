from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user shared by every role of the platform."""

    class Role(models.TextChoices):
        CLIENT = "CLIENT", "Client"
        AGENT = "AGENT", "Agent"
        RESPONSABLE = "RESPONSABLE", "Responsable"

    role = models.CharField(max_length=11, choices=Role.choices)

    def __str__(self) -> str:
        return self.get_full_name() or self.username


class Client(models.Model):
    """Business profile attached to a user with the CLIENT role."""

    user = models.OneToOneField(
        User,
        on_delete=models.PROTECT,
        related_name="client_profile",
    )
    raison_sociale = models.CharField(max_length=255)
    telephone = models.CharField(max_length=32, blank=True)
    adresse = models.CharField(max_length=255, blank=True)

    def __str__(self) -> str:
        return self.raison_sociale


class Agent(models.Model):
    """Business profile attached to a user with the AGENT role."""

    user = models.OneToOneField(
        User,
        on_delete=models.PROTECT,
        related_name="agent_profile",
    )
    matricule = models.CharField(max_length=64, unique=True)

    def __str__(self) -> str:
        return f"{self.matricule} — {self.user}"
