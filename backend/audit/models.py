from django.conf import settings
from django.db import models


class JournalAudit(models.Model):
    """Trace des opérations sensibles, sans secret ni jeton."""

    class Action(models.TextChoices):
        CONNEXION = "CONNEXION", "Connexion"
        ECHEC_CONNEXION = "ECHEC_CONNEXION", "Échec de connexion"
        DECONNEXION = "DECONNEXION", "Déconnexion"
        CREATION_COMPTE = "CREATION_COMPTE", "Création de compte"
        ACTIVATION_COMPTE = "ACTIVATION_COMPTE", "Activation de compte"
        DESACTIVATION_COMPTE = "DESACTIVATION_COMPTE", "Désactivation de compte"
        CREATION_BOISSON = "CREATION_BOISSON", "Création de boisson"
        MODIFICATION_BOISSON = "MODIFICATION_BOISSON", "Modification de boisson"
        ACTIVATION_BOISSON = "ACTIVATION_BOISSON", "Activation de boisson"
        DESACTIVATION_BOISSON = "DESACTIVATION_BOISSON", "Désactivation de boisson"
        CREATION_POINT = "CREATION_POINT", "Création de point de dépôt"
        MODIFICATION_POINT = "MODIFICATION_POINT", "Modification de point de dépôt"
        ACTIVATION_POINT = "ACTIVATION_POINT", "Activation de point de dépôt"
        DESACTIVATION_POINT = "DESACTIVATION_POINT", "Désactivation de point de dépôt"
        SOUMISSION_DEMANDE = "SOUMISSION_DEMANDE", "Soumission de demande"
        AFFECTATION_DEMANDE = "AFFECTATION_DEMANDE", "Affectation de demande"
        DEMARRAGE_DEMANDE = "DEMARRAGE_DEMANDE", "Démarrage de livraison"
        ANNULATION_DEMANDE = "ANNULATION_DEMANDE", "Annulation de demande"
        CLOTURE_DEMANDE = "CLOTURE_DEMANDE", "Clôture partielle de demande"
        ENREGISTREMENT_DEPOT = "ENREGISTREMENT_DEPOT", "Enregistrement de dépôt"
        ENCAISSEMENT = "ENCAISSEMENT", "Encaissement"

    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="journal_audit",
    )
    action = models.CharField(max_length=32, choices=Action.choices)
    objet_type = models.CharField(max_length=64, blank=True)
    objet_id = models.CharField(max_length=64, blank=True)
    adresse_ip = models.GenericIPAddressField(null=True, blank=True)
    metadonnees = models.JSONField(default=dict, blank=True)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name = "entrée du journal d'audit"
        verbose_name_plural = "journal d'audit"
        indexes = [
            models.Index(fields=["date"], name="audit_date_idx"),
            models.Index(fields=["action"], name="audit_action_idx"),
            models.Index(
                fields=["objet_type", "objet_id"],
                name="audit_objet_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.get_action_display()} — {self.objet_type} {self.objet_id}".strip()
