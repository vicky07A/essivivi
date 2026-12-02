from django.core.validators import MinValueValidator
from django.db import models


class Boisson(models.Model):
    """Produit vendu par ESSIVIVI (prix courant en XOF)."""

    code = models.CharField(max_length=64, unique=True)
    nom = models.CharField(max_length=255)
    type = models.CharField(max_length=64, blank=True)
    unite_vente = models.CharField(max_length=64)
    prix_unitaire = models.PositiveIntegerField(validators=[MinValueValidator(0)])
    actif = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "boisson"
        verbose_name_plural = "boissons"

    def __str__(self) -> str:
        return f"{self.code} — {self.nom}"


class PointDepot(models.Model):
    """Point de vente appartenant à un client."""

    class Type(models.TextChoices):
        BAR = "BAR", "Bar"
        RESTAURANT = "RESTAURANT", "Restaurant"
        CAFETERIA = "CAFETERIA", "Cafétéria"
        AUTRE = "AUTRE", "Autre"

    client = models.ForeignKey(
        "accounts.Client",
        on_delete=models.PROTECT,
        related_name="points_depot",
    )
    nom = models.CharField(max_length=255)
    type = models.CharField(max_length=16, choices=Type.choices, default=Type.AUTRE)
    adresse = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    actif = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "point de dépôt"
        verbose_name_plural = "points de dépôt"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    latitude__gte=-90,
                    latitude__lte=90,
                    longitude__gte=-180,
                    longitude__lte=180,
                ),
                name="pointdepot_coordonnees_valides",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.nom} ({self.client})"
