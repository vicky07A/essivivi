from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Depot(models.Model):
    """Livraison constatée chez un point de dépôt."""

    point_depot = models.ForeignKey(
        "catalogue.PointDepot",
        on_delete=models.PROTECT,
        related_name="depots",
    )
    agent = models.ForeignKey(
        "accounts.Agent",
        on_delete=models.PROTECT,
        related_name="depots",
    )
    affectation = models.ForeignKey(
        "commandes.Affectation",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="depots",
    )
    date_depot = models.DateTimeField(default=timezone.now)
    date_saisie = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_depot", "-id"]
        verbose_name = "dépôt"
        verbose_name_plural = "dépôts"
        indexes = [
            models.Index(fields=["date_depot"], name="depot_date_idx"),
            models.Index(fields=["agent"], name="depot_agent_idx"),
            models.Index(fields=["point_depot"], name="depot_point_idx"),
        ]

    @property
    def demande(self):
        return self.affectation.demande if self.affectation_id else None

    @property
    def montant(self) -> int:
        return sum(ligne.montant for ligne in self.lignes.all())

    @property
    def montant_paye(self) -> int:
        return sum(paiement.montant for paiement in self.paiements.all())

    @property
    def reste_a_payer(self) -> int:
        return max(self.montant - self.montant_paye, 0)

    def __str__(self) -> str:
        return f"Dépôt #{self.pk} — {self.point_depot}"


class LigneDepot(models.Model):
    """Boisson livrée, éventuellement rattachée à une ligne de demande."""

    depot = models.ForeignKey(
        Depot,
        on_delete=models.CASCADE,
        related_name="lignes",
    )
    boisson = models.ForeignKey(
        "catalogue.Boisson",
        on_delete=models.PROTECT,
        related_name="lignes_depot",
    )
    ligne_demande = models.ForeignKey(
        "commandes.LigneDemande",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="lignes_depot",
    )
    quantite = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    prix_unitaire = models.PositiveIntegerField(validators=[MinValueValidator(0)])

    class Meta:
        verbose_name = "ligne de dépôt"
        verbose_name_plural = "lignes de dépôt"
        constraints = [
            models.UniqueConstraint(
                fields=["depot", "boisson"],
                name="lignedepot_boisson_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(quantite__gt=0),
                name="lignedepot_quantite_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(prix_unitaire__gte=0),
                name="lignedepot_prix_positif",
            ),
        ]

    @property
    def montant(self) -> int:
        return self.quantite * self.prix_unitaire

    def __str__(self) -> str:
        return f"{self.boisson} x{self.quantite}"


class Paiement(models.Model):
    """Encaissement rattaché à un dépôt."""

    class Mode(models.TextChoices):
        ESPECES = "ESPECES", "Espèces"
        MOBILE_MONEY = "MOBILE_MONEY", "Mobile money"
        VIREMENT = "VIREMENT", "Virement"
        CHEQUE = "CHEQUE", "Chèque"
        AUTRE = "AUTRE", "Autre"

    depot = models.ForeignKey(
        Depot,
        on_delete=models.PROTECT,
        related_name="paiements",
    )
    agent = models.ForeignKey(
        "accounts.Agent",
        on_delete=models.PROTECT,
        related_name="paiements",
    )
    montant = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    mode = models.CharField(
        max_length=20,
        choices=Mode.choices,
        default=Mode.ESPECES,
    )
    reference = models.CharField(max_length=100, blank=True)
    date_encaissement = models.DateTimeField(default=timezone.now)
    date_saisie = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_encaissement", "-id"]
        verbose_name = "paiement"
        verbose_name_plural = "paiements"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(montant__gt=0),
                name="paiement_montant_positif",
            ),
        ]
        indexes = [
            models.Index(fields=["depot"], name="paiement_depot_idx"),
            models.Index(
                fields=["date_encaissement"],
                name="paiement_date_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"Paiement #{self.pk} — {self.montant} F"


class CleIdempotence(models.Model):
    """Mémorise le résultat d'une écriture mobile pour éviter les doublons."""

    utilisateur = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="cles_idempotence",
    )
    action = models.CharField(max_length=64)
    cle = models.CharField(max_length=128)
    empreinte = models.CharField(max_length=64)
    code_http = models.PositiveSmallIntegerField()
    reponse = models.JSONField()
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "clé d'idempotence"
        verbose_name_plural = "clés d'idempotence"
        constraints = [
            models.UniqueConstraint(
                fields=["utilisateur", "action", "cle"],
                name="idempotence_cle_unique",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.action}:{self.cle}"
