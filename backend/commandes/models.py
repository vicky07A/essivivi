import uuid

from django.core.validators import MinValueValidator
from django.db import models


class Demande(models.Model):
    """Demande de livraison passée par un client sur l'un de ses points."""

    class Statut(models.TextChoices):
        SOUMISE = "SOUMISE", "Soumise"
        AFFECTEE = "AFFECTEE", "Affectée"
        EN_LIVRAISON = "EN_LIVRAISON", "En livraison"
        PARTIELLE = "PARTIELLE", "Partiellement livrée"
        LIVREE = "LIVREE", "Livrée"
        CLOTUREE_PARTIELLE = "CLOTUREE_PARTIELLE", "Clôturée partiellement"
        ANNULEE = "ANNULEE", "Annulée"

    reference = models.CharField(max_length=32, unique=True, editable=False, blank=True)
    point_depot = models.ForeignKey(
        "catalogue.PointDepot",
        on_delete=models.PROTECT,
        related_name="demandes",
    )
    statut = models.CharField(
        max_length=20,
        choices=Statut.choices,
        default=Statut.SOUMISE,
    )
    date_soumission = models.DateTimeField(auto_now_add=True)
    commentaire = models.TextField(blank=True)

    class Meta:
        ordering = ["-date_soumission"]
        verbose_name = "demande"
        verbose_name_plural = "demandes"
        indexes = [
            models.Index(fields=["statut"], name="demande_statut_idx"),
            models.Index(fields=["date_soumission"], name="demande_date_idx"),
        ]

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = f"DEM-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)

    @property
    def client(self):
        return self.point_depot.client

    @property
    def total(self) -> int:
        return sum(ligne.montant for ligne in self.lignes.all())

    def __str__(self) -> str:
        return f"{self.reference} ({self.get_statut_display()})"


class LigneDemande(models.Model):
    """Boisson demandée, avec un prix unitaire figé à la soumission."""

    demande = models.ForeignKey(
        Demande,
        on_delete=models.CASCADE,
        related_name="lignes",
    )
    boisson = models.ForeignKey(
        "catalogue.Boisson",
        on_delete=models.PROTECT,
        related_name="lignes_demande",
    )
    quantite = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    prix_unitaire = models.PositiveIntegerField(validators=[MinValueValidator(0)])

    class Meta:
        verbose_name = "ligne de demande"
        verbose_name_plural = "lignes de demande"
        constraints = [
            models.UniqueConstraint(
                fields=["demande", "boisson"],
                name="lignedemande_boisson_unique",
            ),
            models.CheckConstraint(
                condition=models.Q(quantite__gt=0),
                name="lignedemande_quantite_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(prix_unitaire__gte=0),
                name="lignedemande_prix_positif",
            ),
        ]

    @property
    def montant(self) -> int:
        return self.quantite * self.prix_unitaire

    @property
    def quantite_livree(self) -> int:
        return sum(ligne.quantite for ligne in self.lignes_depot.all())

    @property
    def quantite_restante(self) -> int:
        return max(self.quantite - self.quantite_livree, 0)

    def __str__(self) -> str:
        return f"{self.boisson} x{self.quantite}"


class Affectation(models.Model):
    """Affectation d'un agent à une demande, conservée après réaffectation."""

    demande = models.ForeignKey(
        Demande,
        on_delete=models.PROTECT,
        related_name="affectations",
    )
    agent = models.ForeignKey(
        "accounts.Agent",
        on_delete=models.PROTECT,
        related_name="affectations",
    )
    responsable = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="affectations_effectuees",
    )
    date_debut = models.DateTimeField(auto_now_add=True)
    date_fin = models.DateTimeField(null=True, blank=True)
    motif = models.TextField(blank=True)

    class Meta:
        ordering = ["-date_debut"]
        verbose_name = "affectation"
        verbose_name_plural = "affectations"
        constraints = [
            models.UniqueConstraint(
                fields=["demande"],
                condition=models.Q(date_fin__isnull=True),
                name="affectation_ouverte_unique",
            ),
        ]
        indexes = [
            models.Index(fields=["agent"], name="affectation_agent_idx"),
            models.Index(fields=["date_debut"], name="affectation_debut_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.demande} → {self.agent}"


class EvenementDemande(models.Model):
    """Journal des transitions d'état d'une demande."""

    demande = models.ForeignKey(
        Demande,
        on_delete=models.PROTECT,
        related_name="evenements",
    )
    utilisateur = models.ForeignKey(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="evenements_demande",
    )
    etat_precedent = models.CharField(
        max_length=20,
        choices=Demande.Statut.choices,
        blank=True,
    )
    nouvel_etat = models.CharField(max_length=20, choices=Demande.Statut.choices)
    motif = models.TextField(blank=True)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date"]
        verbose_name = "événement de demande"
        verbose_name_plural = "événements de demande"
        indexes = [
            models.Index(
                fields=["demande", "date"],
                name="evenement_demande_date_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.demande} : {self.etat_precedent or '—'} → {self.nouvel_etat}"
