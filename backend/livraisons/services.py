from audit import services as audit_services
from audit.models import JournalAudit
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from accounts.models import Agent
from catalogue.models import Boisson, PointDepot
from commandes.models import Affectation, Demande, EvenementDemande, LigneDemande

from .exceptions import (
    AccesRefuse,
    AffectationInvalide,
    AgentInvalide,
    DepotInvalide,
    LignesInvalides,
    MontantDepasse,
    PaiementInvalide,
    QuantiteDepassee,
    StatutInvalide,
)
from .models import Depot, LigneDepot, Paiement


class DepotService:
    @staticmethod
    def _resolve_agent(agent_user) -> Agent:
        agent = (
            Agent.objects.select_related("user")
            .filter(user=agent_user)
            .first()
        )
        if agent is None or not agent.user.is_active:
            raise AgentInvalide("Agent introuvable ou inactif.")
        return agent

    @staticmethod
    def _quantite_valide(quantite) -> int:
        if (
            not isinstance(quantite, int)
            or isinstance(quantite, bool)
            or quantite <= 0
        ):
            raise LignesInvalides(
                "Les quantités doivent être des entiers strictement positifs."
            )
        return quantite

    @staticmethod
    def _prepare_lignes_liees(demande, lignes):
        if not lignes:
            raise LignesInvalides("Le dépôt doit contenir au moins une ligne.")

        prepared = []
        seen_boissons = set()
        for item in lignes:
            quantite = DepotService._quantite_valide(item.get("quantite"))
            ligne_demande = item.get("ligne_demande")
            if isinstance(ligne_demande, LigneDemande):
                if ligne_demande.demande_id != demande.pk:
                    raise LignesInvalides(
                        "La ligne de demande n'appartient pas à cette demande."
                    )
                ligne = ligne_demande
            else:
                ligne_id = item.get("ligne_demande_id", ligne_demande)
                ligne = (
                    LigneDemande.objects.select_related("boisson")
                    .filter(pk=ligne_id, demande=demande)
                    .first()
                )
                if ligne is None:
                    raise LignesInvalides(
                        "La ligne de demande est introuvable pour cette demande."
                    )

            if ligne.boisson_id in seen_boissons:
                raise LignesInvalides(
                    "Une boisson ne peut apparaître qu'une fois par dépôt."
                )
            seen_boissons.add(ligne.boisson_id)

            deja_livre = (
                LigneDepot.objects.filter(ligne_demande=ligne).aggregate(
                    total=Sum("quantite")
                )["total"]
                or 0
            )
            reste = ligne.quantite - deja_livre
            if quantite > reste:
                raise QuantiteDepassee(
                    f"Quantité trop élevée pour {ligne.boisson.nom} : "
                    f"il reste {reste} à livrer."
                )
            prepared.append((ligne, quantite))

        return prepared

    @staticmethod
    def _prepare_lignes_directes(lignes):
        if not lignes:
            raise LignesInvalides("Le dépôt doit contenir au moins une ligne.")

        prepared = []
        seen_boissons = set()
        for item in lignes:
            quantite = DepotService._quantite_valide(item.get("quantite"))
            boisson = item.get("boisson")
            if isinstance(boisson, Boisson):
                if not boisson.actif:
                    raise LignesInvalides("Boisson inactive.")
            else:
                boisson_id = item.get("boisson_id", boisson)
                boisson = Boisson.objects.filter(
                    pk=boisson_id, actif=True
                ).first()
                if boisson is None:
                    raise LignesInvalides("Boisson introuvable ou inactive.")

            if boisson.pk in seen_boissons:
                raise LignesInvalides(
                    "Une boisson ne peut apparaître qu'une fois par dépôt."
                )
            seen_boissons.add(boisson.pk)
            prepared.append((boisson, quantite))

        return prepared

    @staticmethod
    def _statut_apres_depot(demande) -> str:
        for ligne in demande.lignes.all():
            livre = (
                LigneDepot.objects.filter(ligne_demande=ligne).aggregate(
                    total=Sum("quantite")
                )["total"]
                or 0
            )
            if livre < ligne.quantite:
                return Demande.Statut.PARTIELLE
        return Demande.Statut.LIVREE

    @staticmethod
    def _enregistrer_lie(*, agent, affectation_id, point_depot_id, lignes, date_depot):
        affectation_meta = (
            Affectation.objects.select_related("demande")
            .filter(pk=affectation_id)
            .first()
        )
        if affectation_meta is None:
            raise AffectationInvalide("Affectation introuvable.")

        demande = (
            Demande.objects.select_for_update()
            .select_related("point_depot")
            .get(pk=affectation_meta.demande_id)
        )

        affectation = (
            Affectation.objects.select_for_update()
            .select_related("agent__user")
            .filter(pk=affectation_id, date_fin__isnull=True)
            .first()
        )
        if affectation is None:
            raise AffectationInvalide("Cette affectation n'est plus ouverte.")
        if affectation.agent_id != agent.pk:
            raise AccesRefuse("Vous n'êtes pas l'agent affecté à cette demande.")
        if point_depot_id is not None and int(point_depot_id) != demande.point_depot_id:
            raise DepotInvalide(
                "Le point de dépôt ne correspond pas à la demande."
            )
        if demande.statut not in (
            Demande.Statut.EN_LIVRAISON,
            Demande.Statut.PARTIELLE,
        ):
            raise StatutInvalide(
                "La demande doit être en livraison pour enregistrer un dépôt."
            )

        prepared = DepotService._prepare_lignes_liees(demande, lignes)

        depot = Depot.objects.create(
            point_depot=demande.point_depot,
            agent=agent,
            affectation=affectation,
            date_depot=date_depot or timezone.now(),
        )
        LigneDepot.objects.bulk_create(
            [
                LigneDepot(
                    depot=depot,
                    boisson=ligne.boisson,
                    ligne_demande=ligne,
                    quantite=quantite,
                    prix_unitaire=ligne.prix_unitaire,
                )
                for ligne, quantite in prepared
            ]
        )

        ancien = demande.statut
        nouveau = DepotService._statut_apres_depot(demande)
        demande.statut = nouveau
        demande.save(update_fields=["statut"])
        EvenementDemande.objects.create(
            demande=demande,
            utilisateur=agent.user,
            etat_precedent=ancien,
            nouvel_etat=nouveau,
            motif=f"Dépôt #{depot.pk}",
        )
        audit_services.enregistrer(
            action=JournalAudit.Action.ENREGISTREMENT_DEPOT,
            auteur=agent.user,
            objet=depot,
            metadonnees={
                "demande_id": demande.pk,
                "reference": demande.reference,
                "nouvel_etat": nouveau,
                "nombre_lignes": len(prepared),
            },
        )
        return depot

    @staticmethod
    def _enregistrer_direct(*, agent, point_depot_id, lignes, date_depot):
        point = PointDepot.objects.filter(
            pk=point_depot_id, actif=True
        ).first()
        if point is None:
            raise DepotInvalide("Point de dépôt introuvable ou inactif.")

        prepared = DepotService._prepare_lignes_directes(lignes)

        depot = Depot.objects.create(
            point_depot=point,
            agent=agent,
            affectation=None,
            date_depot=date_depot or timezone.now(),
        )
        LigneDepot.objects.bulk_create(
            [
                LigneDepot(
                    depot=depot,
                    boisson=boisson,
                    ligne_demande=None,
                    quantite=quantite,
                    prix_unitaire=boisson.prix_unitaire,
                )
                for boisson, quantite in prepared
            ]
        )
        audit_services.enregistrer(
            action=JournalAudit.Action.ENREGISTREMENT_DEPOT,
            auteur=agent.user,
            objet=depot,
            metadonnees={
                "vente_directe": True,
                "point_depot_id": point.pk,
                "nombre_lignes": len(prepared),
            },
        )
        return depot

    @staticmethod
    def enregistrer(
        *,
        agent_user,
        lignes,
        affectation_id=None,
        point_depot_id=None,
        date_depot=None,
    ):
        agent = DepotService._resolve_agent(agent_user)
        if (affectation_id is None) == (point_depot_id is None):
            raise DepotInvalide(
                "Indiquez soit une affectation, soit un point de dépôt direct."
            )

        with transaction.atomic():
            if affectation_id is not None:
                return DepotService._enregistrer_lie(
                    agent=agent,
                    affectation_id=int(affectation_id),
                    point_depot_id=point_depot_id,
                    lignes=lignes,
                    date_depot=date_depot,
                )
            return DepotService._enregistrer_direct(
                agent=agent,
                point_depot_id=int(point_depot_id),
                lignes=lignes,
                date_depot=date_depot,
            )


class PaiementService:
    @staticmethod
    def encaisser(
        *,
        agent_user,
        depot_id,
        montant,
        mode=Paiement.Mode.ESPECES,
        reference="",
        date_encaissement=None,
    ):
        if (
            not isinstance(montant, int)
            or isinstance(montant, bool)
            or montant <= 0
        ):
            raise PaiementInvalide(
                "Le montant doit être un entier strictement positif."
            )
        if mode not in Paiement.Mode.values:
            raise PaiementInvalide("Mode d'encaissement invalide.")
        reference = (reference or "").strip()
        if len(reference) > 100:
            raise PaiementInvalide(
                "La référence ne peut pas dépasser 100 caractères."
            )

        agent = DepotService._resolve_agent(agent_user)

        with transaction.atomic():
            depot = (
                Depot.objects.select_for_update()
                .select_related("agent__user")
                .filter(pk=depot_id)
                .first()
            )
            if depot is None:
                raise DepotInvalide("Dépôt introuvable.")
            if depot.agent_id != agent.pk:
                raise AccesRefuse(
                    "Seul l'agent auteur du dépôt peut enregistrer le paiement."
                )

            deja_paye = (
                Paiement.objects.filter(depot=depot).aggregate(
                    total=Sum("montant")
                )["total"]
                or 0
            )
            total = depot.montant
            if deja_paye + montant > total:
                raise MontantDepasse(
                    f"Le montant dépasse le reste à payer ({total - deja_paye} F)."
                )

            paiement = Paiement.objects.create(
                depot=depot,
                agent=agent,
                montant=montant,
                mode=mode,
                reference=reference,
                date_encaissement=date_encaissement or timezone.now(),
            )
            audit_services.enregistrer(
                action=JournalAudit.Action.ENCAISSEMENT,
                auteur=agent.user,
                objet=paiement,
                metadonnees={
                    "depot_id": depot.pk,
                    "montant": montant,
                    "mode": mode,
                    "reference": reference,
                },
            )
            return paiement
