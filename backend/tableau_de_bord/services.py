from datetime import date, datetime

from django.db.models import Count, F, Sum

from accounts.models import Agent
from livraisons.models import Depot, LigneDepot, Paiement


def _parse_date(value):
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def _parse_id(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _montant_ligne():
    return Sum(F("quantite") * F("prix_unitaire"))


class RapportService:
    @staticmethod
    def generer(
        *,
        date_debut=None,
        date_fin=None,
        agent_id=None,
        point_depot_id=None,
    ):
        debut = _parse_date(date_debut)
        fin = _parse_date(date_fin)
        if debut and fin and debut > fin:
            debut, fin = fin, debut
        agent = _parse_id(agent_id)
        point = _parse_id(point_depot_id)

        depots = Depot.objects.all()
        if debut:
            depots = depots.filter(date_depot__date__gte=debut)
        if fin:
            depots = depots.filter(date_depot__date__lte=fin)
        if agent:
            depots = depots.filter(agent_id=agent)
        if point:
            depots = depots.filter(point_depot_id=point)

        lignes = LigneDepot.objects.filter(depot__in=depots)
        totaux = lignes.aggregate(
            quantite_totale=Sum("quantite"),
            montant_total=_montant_ligne(),
        )
        chiffre_affaires = totaux["montant_total"] or 0
        quantite_totale = totaux["quantite_totale"] or 0

        paiements = Paiement.objects.all()
        if debut:
            paiements = paiements.filter(date_encaissement__date__gte=debut)
        if fin:
            paiements = paiements.filter(date_encaissement__date__lte=fin)
        if agent:
            paiements = paiements.filter(agent_id=agent)
        if point:
            paiements = paiements.filter(depot__point_depot_id=point)

        encaissements = (
            paiements.aggregate(total=Sum("montant"))["total"] or 0
        )
        paiements_depots = (
            Paiement.objects.filter(depot__in=depots)
            .aggregate(total=Sum("montant"))["total"]
            or 0
        )

        quantites = list(
            lignes.values(
                "boisson_id",
                "boisson__nom",
                "boisson__unite_vente",
            )
            .annotate(
                quantite_livree=Sum("quantite"),
                montant=_montant_ligne(),
            )
            .order_by("-montant", "boisson__nom")
        )

        ca_par_jour = list(
            lignes.values("depot__date_depot__date")
            .annotate(montant=_montant_ligne(), nombre_depots=Count("depot", distinct=True))
            .order_by("depot__date_depot__date")
        )
        for ligne in ca_par_jour:
            ligne["date"] = ligne.pop("depot__date_depot__date").isoformat()

        encaissements_par_jour = list(
            paiements.values("date_encaissement__date")
            .annotate(montant=Sum("montant"))
            .order_by("date_encaissement__date")
        )
        for ligne in encaissements_par_jour:
            ligne["date"] = ligne.pop("date_encaissement__date").isoformat()

        points = list(
            lignes.values(
                "depot__point_depot_id",
                "depot__point_depot__nom",
                "depot__point_depot__client__raison_sociale",
            )
            .annotate(
                montant=_montant_ligne(),
                quantite_livree=Sum("quantite"),
                nombre_depots=Count("depot", distinct=True),
            )
            .order_by("-montant", "depot__point_depot__nom")
        )
        for ligne in points:
            ligne["point_depot_id"] = ligne.pop("depot__point_depot_id")
            ligne["point_depot__nom"] = ligne.pop("depot__point_depot__nom")
            ligne["client"] = ligne.pop(
                "depot__point_depot__client__raison_sociale"
            )

        ca_agents = {
            ligne["depot__agent_id"]: ligne
            for ligne in lignes.values("depot__agent_id").annotate(
                montant=_montant_ligne(),
                quantite_livree=Sum("quantite"),
                nombre_depots=Count("depot", distinct=True),
            )
        }
        encaissements_agents = {
            ligne["agent_id"]: ligne["montant"] or 0
            for ligne in paiements.values("agent_id").annotate(
                montant=Sum("montant")
            )
        }
        agents = []
        for agent_obj in Agent.objects.filter(
            pk__in=set(ca_agents) | set(encaissements_agents)
        ).select_related("user"):
            ligne = ca_agents.get(agent_obj.pk, {})
            agents.append(
                {
                    "agent_id": agent_obj.pk,
                    "matricule": agent_obj.matricule,
                    "nom": agent_obj.user.get_full_name()
                    or agent_obj.user.username,
                    "nombre_depots": ligne.get("nombre_depots", 0),
                    "quantite_livree": ligne.get("quantite_livree", 0) or 0,
                    "montant": ligne.get("montant", 0) or 0,
                    "encaisse": encaissements_agents.get(agent_obj.pk, 0),
                }
            )
        agents.sort(key=lambda ligne: ligne["montant"], reverse=True)

        return {
            "filtres": {
                "date_debut": debut.isoformat() if debut else "",
                "date_fin": fin.isoformat() if fin else "",
                "agent_id": agent or "",
                "point_depot_id": point or "",
            },
            "resume": {
                "nombre_depots": depots.count(),
                "quantite_totale": quantite_totale,
                "chiffre_affaires": chiffre_affaires,
                "encaissements": encaissements,
                "reste_a_payer": max(chiffre_affaires - paiements_depots, 0),
            },
            "quantites_par_boisson": quantites,
            "chiffre_affaires_par_jour": ca_par_jour,
            "encaissements_par_jour": encaissements_par_jour,
            "points": points,
            "agents": agents,
        }
