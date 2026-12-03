from decimal import Decimal

from django.test import TestCase

from accounts.models import Agent, Client, User
from catalogue.models import Boisson, PointDepot
from commandes.exceptions import TransitionInvalide as DemandeTransitionInvalide
from commandes.models import Demande
from commandes.services import DemandeService

from .exceptions import (
    AccesRefuse,
    AffectationInvalide,
    DepotInvalide,
    IdempotenceConflit,
    LignesInvalides,
    MontantDepasse,
    PaiementInvalide,
    QuantiteDepassee,
    StatutInvalide,
)
from .idempotence import IdempotenceService
from .models import Depot, Paiement
from .services import DepotService, PaiementService

PASSWORD = "MotDePasse!2026"


class LivraisonBaseTestCase(TestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            username="client1", password=PASSWORD, role=User.Role.CLIENT
        )
        self.client_profile = Client.objects.create(
            user=self.client_user, raison_sociale="Client Un"
        )
        self.point = PointDepot.objects.create(
            client=self.client_profile,
            nom="Bar du coin",
            adresse="Lomé",
            latitude=Decimal("6.131944"),
            longitude=Decimal("1.222778"),
        )
        self.boisson = Boisson.objects.create(
            code="B001",
            nom="Bière",
            unite_vente="casier",
            prix_unitaire=3000,
        )
        self.agent_user = User.objects.create_user(
            username="agent1", password=PASSWORD, role=User.Role.AGENT
        )
        self.agent = Agent.objects.create(user=self.agent_user, matricule="AG-001")
        self.other_agent_user = User.objects.create_user(
            username="agent2", password=PASSWORD, role=User.Role.AGENT
        )
        self.other_agent = Agent.objects.create(
            user=self.other_agent_user, matricule="AG-002"
        )
        self.responsable = User.objects.create_user(
            username="resp1", password=PASSWORD, role=User.Role.RESPONSABLE
        )

    def _demande_prete(self, quantite=10):
        demande = DemandeService.soumettre(
            user=self.client_user,
            point_depot_id=self.point.pk,
            lignes=[{"boisson": self.boisson, "quantite": quantite}],
        )
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=self.agent.pk,
            responsable=self.responsable,
        )
        DemandeService.demarrer(
            demande_id=demande.pk,
            agent_user=self.agent_user,
        )
        demande.refresh_from_db()
        return demande

    def _affectation(self, demande):
        return demande.affectations.get(date_fin__isnull=True)

    def _ligne(self, demande):
        return demande.lignes.first()

    def _depot(self, demande, quantite=8):
        return DepotService.enregistrer(
            agent_user=self.agent_user,
            affectation_id=self._affectation(demande).pk,
            lignes=[
                {
                    "ligne_demande_id": self._ligne(demande).pk,
                    "quantite": quantite,
                }
            ],
        )


class DepotServiceTests(LivraisonBaseTestCase):
    def test_depot_partiel_met_a_jour_le_statut(self):
        demande = self._demande_prete()
        depot = self._depot(demande, quantite=8)

        self.assertEqual(Depot.objects.count(), 1)
        self.assertEqual(depot.montant, 24000)
        self.assertEqual(depot.lignes.count(), 1)
        self.assertEqual(depot.lignes.first().prix_unitaire, 3000)
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.PARTIELLE)
        self.assertEqual(demande.evenements.count(), 4)
        self.assertEqual(
            self._ligne(demande).quantite_livree,
            8,
        )
        self.assertEqual(
            self._ligne(demande).quantite_restante,
            2,
        )

    def test_depot_complet_met_a_jour_le_statut(self):
        demande = self._demande_prete()
        self._depot(demande, quantite=10)
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.LIVREE)
        self.assertEqual(self._ligne(demande).quantite_restante, 0)

    def test_deux_depots_completent_la_demande(self):
        demande = self._demande_prete()
        self._depot(demande, quantite=8)
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.PARTIELLE)

        self._depot(demande, quantite=2)
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.LIVREE)
        self.assertEqual(demande.evenements.count(), 5)

    def test_quantite_superieure_refusee(self):
        demande = self._demande_prete()
        with self.assertRaises(QuantiteDepassee):
            self._depot(demande, quantite=11)
        self.assertEqual(Depot.objects.count(), 0)
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.EN_LIVRAISON)

    def test_solde_restant_apres_depot_refuse(self):
        demande = self._demande_prete()
        self._depot(demande, quantite=8)
        with self.assertRaises(QuantiteDepassee):
            self._depot(demande, quantite=3)
        self.assertEqual(Depot.objects.count(), 1)

    def test_autre_agent_refuse(self):
        demande = self._demande_prete()
        with self.assertRaises(AccesRefuse):
            DepotService.enregistrer(
                agent_user=self.other_agent_user,
                affectation_id=self._affectation(demande).pk,
                lignes=[
                    {
                        "ligne_demande_id": self._ligne(demande).pk,
                        "quantite": 5,
                    }
                ],
            )
        self.assertEqual(Depot.objects.count(), 0)

    def test_depot_avant_demarrage_refuse(self):
        demande = DemandeService.soumettre(
            user=self.client_user,
            point_depot_id=self.point.pk,
            lignes=[{"boisson": self.boisson, "quantite": 10}],
        )
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=self.agent.pk,
            responsable=self.responsable,
        )
        affectation = self._affectation(demande)
        with self.assertRaises(StatutInvalide):
            DepotService.enregistrer(
                agent_user=self.agent_user,
                affectation_id=affectation.pk,
                lignes=[
                    {
                        "ligne_demande_id": self._ligne(demande).pk,
                        "quantite": 5,
                    }
                ],
            )

    def test_affectation_fermee_refusee(self):
        from django.utils import timezone

        demande = self._demande_prete()
        affectation = self._affectation(demande)
        affectation.date_fin = timezone.now()
        affectation.save(update_fields=["date_fin"])
        with self.assertRaises(AffectationInvalide):
            DepotService.enregistrer(
                agent_user=self.agent_user,
                affectation_id=affectation.pk,
                lignes=[
                    {
                        "ligne_demande_id": self._ligne(demande).pk,
                        "quantite": 5,
                    }
                ],
            )

    def test_ligne_d_une_autre_demande_refusee(self):
        demande = self._demande_prete()
        autre = self._demande_prete()
        with self.assertRaises(LignesInvalides):
            DepotService.enregistrer(
                agent_user=self.agent_user,
                affectation_id=self._affectation(demande).pk,
                lignes=[
                    {
                        "ligne_demande_id": self._ligne(autre).pk,
                        "quantite": 1,
                    }
                ],
            )

    def test_ligne_en_double_refusee(self):
        demande = self._demande_prete()
        ligne = self._ligne(demande)
        with self.assertRaises(LignesInvalides):
            DepotService.enregistrer(
                agent_user=self.agent_user,
                affectation_id=self._affectation(demande).pk,
                lignes=[
                    {"ligne_demande_id": ligne.pk, "quantite": 1},
                    {"ligne_demande_id": ligne.pk, "quantite": 1},
                ],
            )

    def test_depot_direct_utilise_le_prix_du_catalogue(self):
        depot = DepotService.enregistrer(
            agent_user=self.agent_user,
            point_depot_id=self.point.pk,
            lignes=[{"boisson_id": self.boisson.pk, "quantite": 3}],
        )
        self.assertIsNone(depot.affectation_id)
        self.assertEqual(depot.montant, 9000)
        self.assertEqual(depot.lignes.first().prix_unitaire, 3000)

        self.boisson.prix_unitaire = 4500
        self.boisson.save(update_fields=["prix_unitaire"])
        depot2 = DepotService.enregistrer(
            agent_user=self.agent_user,
            point_depot_id=self.point.pk,
            lignes=[{"boisson_id": self.boisson.pk, "quantite": 1}],
        )
        self.assertEqual(depot2.lignes.first().prix_unitaire, 4500)

    def test_depot_direct_point_inactif_refuse(self):
        self.point.actif = False
        self.point.save(update_fields=["actif"])
        with self.assertRaises(DepotInvalide):
            DepotService.enregistrer(
                agent_user=self.agent_user,
                point_depot_id=self.point.pk,
                lignes=[{"boisson_id": self.boisson.pk, "quantite": 1}],
            )

    def test_depot_direct_boisson_inactive_refusee(self):
        self.boisson.actif = False
        self.boisson.save(update_fields=["actif"])
        with self.assertRaises(LignesInvalides):
            DepotService.enregistrer(
                agent_user=self.agent_user,
                point_depot_id=self.point.pk,
                lignes=[{"boisson_id": self.boisson.pk, "quantite": 1}],
            )

    def test_responsable_ne_peut_pas_annuler_apres_depot(self):
        demande = self._demande_prete()
        self._depot(demande, quantite=5)
        with self.assertRaises(DemandeTransitionInvalide):
            DemandeService.annuler(
                demande_id=demande.pk,
                user=self.responsable,
                motif="Plus possible",
            )


class PaiementServiceTests(LivraisonBaseTestCase):
    def test_paiement_partiel(self):
        demande = self._demande_prete()
        depot = self._depot(demande, quantite=8)
        paiement = PaiementService.encaisser(
            agent_user=self.agent_user,
            depot_id=depot.pk,
            montant=20000,
        )
        self.assertEqual(paiement.mode, Paiement.Mode.ESPECES)
        depot.refresh_from_db()
        self.assertEqual(depot.montant_paye, 20000)
        self.assertEqual(depot.reste_a_payer, 4000)

    def test_paiement_solde_complet(self):
        demande = self._demande_prete()
        depot = self._depot(demande, quantite=8)
        PaiementService.encaisser(
            agent_user=self.agent_user, depot_id=depot.pk, montant=20000
        )
        PaiementService.encaisser(
            agent_user=self.agent_user,
            depot_id=depot.pk,
            montant=4000,
            mode=Paiement.Mode.MOBILE_MONEY,
            reference="MM-001",
        )
        depot.refresh_from_db()
        self.assertEqual(depot.reste_a_payer, 0)
        self.assertEqual(depot.paiements.count(), 2)

    def test_paiement_superieur_au_solde_refuse(self):
        demande = self._demande_prete()
        depot = self._depot(demande, quantite=8)
        with self.assertRaises(MontantDepasse):
            PaiementService.encaisser(
                agent_user=self.agent_user,
                depot_id=depot.pk,
                montant=24001,
            )
        self.assertEqual(Paiement.objects.count(), 0)

    def test_paiement_par_un_autre_agent_refuse(self):
        demande = self._demande_prete()
        depot = self._depot(demande, quantite=8)
        with self.assertRaises(AccesRefuse):
            PaiementService.encaisser(
                agent_user=self.other_agent_user,
                depot_id=depot.pk,
                montant=1000,
            )

    def test_mode_invalide_refuse(self):
        demande = self._demande_prete()
        depot = self._depot(demande, quantite=8)
        with self.assertRaises(PaiementInvalide):
            PaiementService.encaisser(
                agent_user=self.agent_user,
                depot_id=depot.pk,
                montant=1000,
                mode="CRYPTO",
            )

    def test_montant_non_positif_refuse(self):
        demande = self._demande_prete()
        depot = self._depot(demande, quantite=8)
        with self.assertRaises(PaiementInvalide):
            PaiementService.encaisser(
                agent_user=self.agent_user,
                depot_id=depot.pk,
                montant=0,
            )


class IdempotenceServiceTests(LivraisonBaseTestCase):
    def test_meme_cle_et_meme_contenu_rejoue_le_resultat(self):
        appels = {"nombre": 0}

        def fonction():
            appels["nombre"] += 1
            return {"resultat": 42}, 201

        premier = IdempotenceService.executer(
            utilisateur=self.agent_user,
            action="test",
            cle="cle-1",
            payload={"a": 1},
            fonction=fonction,
        )
        second = IdempotenceService.executer(
            utilisateur=self.agent_user,
            action="test",
            cle="cle-1",
            payload={"a": 1},
            fonction=fonction,
        )

        self.assertEqual(appels["nombre"], 1)
        self.assertFalse(premier[2])
        self.assertTrue(second[2])
        self.assertEqual(second[0], {"resultat": 42})
        self.assertEqual(second[1], 201)

    def test_meme_cle_autre_contenu_refuse(self):
        IdempotenceService.executer(
            utilisateur=self.agent_user,
            action="test",
            cle="cle-1",
            payload={"a": 1},
            fonction=lambda: ({"ok": True}, 201),
        )
        with self.assertRaises(IdempotenceConflit):
            IdempotenceService.executer(
                utilisateur=self.agent_user,
                action="test",
                cle="cle-1",
                payload={"a": 2},
                fonction=lambda: ({"ok": True}, 201),
            )

    def test_cles_differentes_executent_deux_fois(self):
        appels = {"nombre": 0}

        def fonction():
            appels["nombre"] += 1
            return {"ok": True}, 201

        IdempotenceService.executer(
            utilisateur=self.agent_user,
            action="test",
            cle="cle-1",
            payload={"a": 1},
            fonction=fonction,
        )
        IdempotenceService.executer(
            utilisateur=self.agent_user,
            action="test",
            cle="cle-2",
            payload={"a": 1},
            fonction=fonction,
        )
        self.assertEqual(appels["nombre"], 2)

    def test_sans_cle_execute_normalement(self):
        appels = {"nombre": 0}

        def fonction():
            appels["nombre"] += 1
            return {"ok": True}, 201

        IdempotenceService.executer(
            utilisateur=self.agent_user,
            action="test",
            cle="",
            payload={"a": 1},
            fonction=fonction,
        )
        IdempotenceService.executer(
            utilisateur=self.agent_user,
            action="test",
            cle="",
            payload={"a": 1},
            fonction=fonction,
        )
        self.assertEqual(appels["nombre"], 2)
