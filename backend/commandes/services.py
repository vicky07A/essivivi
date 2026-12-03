"""Business services for the demande lifecycle.

Every state change happens inside a transaction, with the ``Demande`` row
locked first so concurrent writers cannot corrupt the state machine.
"""

from audit import services as audit_services
from audit.models import JournalAudit
from django.db import transaction
from django.utils import timezone

from accounts.models import Agent
from catalogue.models import Boisson, PointDepot

from .exceptions import (
    AccesRefuse,
    AgentInvalide,
    LignesInvalides,
    MotifRequis,
    PointInvalide,
    TransitionInvalide,
)
from .models import Affectation, Demande, EvenementDemande, LigneDemande


class DemandeService:
    @staticmethod
    def _journaliser(demande, utilisateur, ancien, nouveau, motif=""):
        EvenementDemande.objects.create(
            demande=demande,
            utilisateur=utilisateur,
            etat_precedent=ancien or "",
            nouvel_etat=nouveau,
            motif=motif,
        )
        actions = {
            Demande.Statut.SOUMISE: JournalAudit.Action.SOUMISSION_DEMANDE,
            Demande.Statut.AFFECTEE: JournalAudit.Action.AFFECTATION_DEMANDE,
            Demande.Statut.EN_LIVRAISON: JournalAudit.Action.DEMARRAGE_DEMANDE,
            Demande.Statut.ANNULEE: JournalAudit.Action.ANNULATION_DEMANDE,
            Demande.Statut.CLOTUREE_PARTIELLE: JournalAudit.Action.CLOTURE_DEMANDE,
        }
        action = actions.get(nouveau)
        if action is not None:
            audit_services.enregistrer(
                action=action,
                auteur=utilisateur,
                objet=demande,
                metadonnees={
                    "reference": demande.reference,
                    "etat_precedent": ancien or "",
                    "nouvel_etat": nouveau,
                    "motif": motif,
                },
            )

    @staticmethod
    def _resolve_boisson(item):
        boisson = item.get("boisson")
        if isinstance(boisson, Boisson):
            if not boisson.actif:
                raise LignesInvalides("Boisson inactive.")
            return boisson

        boisson_id = item.get("boisson_id", boisson)
        boisson = Boisson.objects.filter(pk=boisson_id, actif=True).first()
        if boisson is None:
            raise LignesInvalides("Boisson introuvable ou inactive.")
        return boisson

    @staticmethod
    def _prepare_lignes(lignes):
        if not lignes:
            raise LignesInvalides("La demande doit contenir au moins une ligne.")

        prepared = []
        seen = set()
        for item in lignes:
            boisson = DemandeService._resolve_boisson(item)
            quantite = item.get("quantite")
            if (
                not isinstance(quantite, int)
                or isinstance(quantite, bool)
                or quantite <= 0
            ):
                raise LignesInvalides(
                    "Les quantités doivent être des entiers strictement positifs."
                )
            if boisson.pk in seen:
                raise LignesInvalides(
                    "Une boisson ne peut apparaître qu'une fois par demande."
                )
            seen.add(boisson.pk)
            prepared.append((boisson, quantite))
        return prepared

    @staticmethod
    def soumettre(*, user, point_depot_id, lignes, commentaire=""):
        with transaction.atomic():
            point = (
                PointDepot.objects.select_related("client__user")
                .filter(pk=point_depot_id, actif=True)
                .first()
            )
            if point is None:
                raise PointInvalide("Point de dépôt introuvable ou inactif.")
            if point.client.user_id != user.pk:
                raise AccesRefuse("Ce point de dépôt ne vous appartient pas.")

            prepared = DemandeService._prepare_lignes(lignes)

            demande = Demande.objects.create(
                point_depot=point,
                commentaire=commentaire,
            )
            LigneDemande.objects.bulk_create(
                [
                    LigneDemande(
                        demande=demande,
                        boisson=boisson,
                        quantite=quantite,
                        prix_unitaire=boisson.prix_unitaire,
                    )
                    for boisson, quantite in prepared
                ]
            )
            DemandeService._journaliser(
                demande,
                user,
                ancien="",
                nouveau=Demande.Statut.SOUMISE,
            )
            return demande

    @staticmethod
    def affecter(*, demande_id, agent_id, responsable, motif=""):
        with transaction.atomic():
            demande = Demande.objects.select_for_update().get(pk=demande_id)
            if demande.statut not in (Demande.Statut.SOUMISE, Demande.Statut.AFFECTEE):
                raise TransitionInvalide(
                    "La demande ne peut plus être affectée à ce stade."
                )

            agent = (
                Agent.objects.select_related("user")
                .filter(pk=agent_id)
                .first()
            )
            if agent is None or not agent.user.is_active:
                raise AgentInvalide("Agent introuvable ou inactif.")

            now = timezone.now()
            Affectation.objects.filter(
                demande=demande, date_fin__isnull=True
            ).update(date_fin=now, motif=motif or "Réaffectation")

            Affectation.objects.create(
                demande=demande,
                agent=agent,
                responsable=responsable,
                motif=motif,
            )

            ancien = demande.statut
            demande.statut = Demande.Statut.AFFECTEE
            demande.save(update_fields=["statut"])
            DemandeService._journaliser(
                demande, responsable, ancien, demande.statut, motif
            )
            return demande

    @staticmethod
    def demarrer(*, demande_id, agent_user):
        with transaction.atomic():
            demande = Demande.objects.select_for_update().get(pk=demande_id)
            if demande.statut != Demande.Statut.AFFECTEE:
                raise TransitionInvalide(
                    "La demande doit être affectée avant le départ."
                )

            affectation = (
                demande.affectations.filter(date_fin__isnull=True)
                .select_related("agent__user")
                .first()
            )
            if affectation is None or affectation.agent.user_id != agent_user.pk:
                raise AccesRefuse("Vous n'êtes pas l'agent affecté à cette demande.")

            ancien = demande.statut
            demande.statut = Demande.Statut.EN_LIVRAISON
            demande.save(update_fields=["statut"])
            DemandeService._journaliser(
                demande, agent_user, ancien, demande.statut
            )
            return demande

    @staticmethod
    def annuler(*, demande_id, user, motif=""):
        with transaction.atomic():
            demande = (
                Demande.objects.select_for_update()
                .select_related("point_depot__client")
                .get(pk=demande_id)
            )

            if user.role == user.Role.CLIENT:
                if demande.point_depot.client.user_id != user.pk:
                    raise AccesRefuse("Cette demande ne vous appartient pas.")
                if demande.statut != Demande.Statut.SOUMISE:
                    raise TransitionInvalide(
                        "La demande ne peut plus être annulée par le client."
                    )
            elif user.role == user.Role.RESPONSABLE:
                if not motif.strip():
                    raise MotifRequis("Un motif est requis pour cette annulation.")
                if demande.statut not in (
                    Demande.Statut.SOUMISE,
                    Demande.Statut.AFFECTEE,
                    Demande.Statut.EN_LIVRAISON,
                ):
                    raise TransitionInvalide(
                        "La demande ne peut pas être annulée à ce stade."
                    )
                if demande.affectations.filter(depots__isnull=False).exists():
                    raise TransitionInvalide(
                        "La demande ne peut plus être annulée après un dépôt."
                    )
            else:
                raise AccesRefuse("Ce rôle n'est pas autorisé à annuler une demande.")

            ancien = demande.statut
            demande.statut = Demande.Statut.ANNULEE
            demande.save(update_fields=["statut"])
            DemandeService._journaliser(demande, user, ancien, demande.statut, motif)
            return demande

    @staticmethod
    def cloturer_partiel(*, demande_id, responsable, motif):
        with transaction.atomic():
            demande = Demande.objects.select_for_update().get(pk=demande_id)
            if demande.statut != Demande.Statut.PARTIELLE:
                raise TransitionInvalide(
                    "Seule une demande partiellement livrée peut être clôturée."
                )
            if not motif.strip():
                raise MotifRequis("Un motif est requis pour clôturer le solde.")

            ancien = demande.statut
            demande.statut = Demande.Statut.CLOTUREE_PARTIELLE
            demande.save(update_fields=["statut"])
            DemandeService._journaliser(demande, responsable, ancien, demande.statut, motif)
            return demande
