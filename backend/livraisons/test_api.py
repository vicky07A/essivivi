from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Agent, Client, User
from catalogue.models import Boisson, PointDepot
from commandes.models import Demande
from commandes.services import DemandeService

from .models import Depot, Paiement
from .services import DepotService

PASSWORD = "MotDePasse!2026"


class DepotApiBaseTestCase(APITestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            username="client1", password=PASSWORD, role=User.Role.CLIENT
        )
        self.other_client_user = User.objects.create_user(
            username="client2", password=PASSWORD, role=User.Role.CLIENT
        )
        self.client_profile = Client.objects.create(
            user=self.client_user, raison_sociale="Client Un"
        )
        self.other_client_profile = Client.objects.create(
            user=self.other_client_user, raison_sociale="Client Deux"
        )
        self.point = PointDepot.objects.create(
            client=self.client_profile,
            nom="Bar du coin",
            adresse="Lomé",
            latitude=Decimal("6.131944"),
            longitude=Decimal("1.222778"),
        )
        self.other_point = PointDepot.objects.create(
            client=self.other_client_profile,
            nom="Restaurant d'en face",
            adresse="Lomé",
            latitude=Decimal("6.132000"),
            longitude=Decimal("1.223000"),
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

    def _demande_prete(self, agent=None, point=None, quantite=10):
        point = point or self.point
        agent = agent or self.agent
        demande = DemandeService.soumettre(
            user=point.client.user,
            point_depot_id=point.pk,
            lignes=[{"boisson": self.boisson, "quantite": quantite}],
        )
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=agent.pk,
            responsable=self.responsable,
        )
        DemandeService.demarrer(
            demande_id=demande.pk,
            agent_user=agent.user,
        )
        demande.refresh_from_db()
        return demande, demande.affectations.get(date_fin__isnull=True)

    def _payload_depot(self, demande, affectation, quantite=8):
        return {
            "affectation_id": affectation.pk,
            "lignes": [
                {
                    "ligne_demande_id": demande.lignes.first().pk,
                    "quantite": quantite,
                }
            ],
        }


class DepotApiTests(DepotApiBaseTestCase):
    def test_agent_cree_un_depot(self):
        demande, affectation = self._demande_prete()
        self.client.force_authenticate(user=self.agent_user)

        response = self.client.post(
            "/api/v1/depots/",
            self._payload_depot(demande, affectation),
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["montant"], 24000)
        self.assertEqual(response.data["reste_a_payer"], 24000)
        self.assertEqual(response.data["demande"], demande.pk)
        self.assertEqual(len(response.data["lignes"]), 1)
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.PARTIELLE)

    def test_client_ne_peut_pas_creer_un_depot(self):
        demande, affectation = self._demande_prete()
        self.client.force_authenticate(user=self.client_user)
        response = self.client.post(
            "/api/v1/depots/",
            self._payload_depot(demande, affectation),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_agent_ne_peut_pas_livrer_la_mission_d_un_autre(self):
        demande, affectation = self._demande_prete()
        self.client.force_authenticate(user=self.other_agent_user)
        response = self.client.post(
            "/api/v1/depots/",
            self._payload_depot(demande, affectation),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Depot.objects.count(), 0)

    def test_depot_direct(self):
        self.client.force_authenticate(user=self.agent_user)
        response = self.client.post(
            "/api/v1/depots/",
            {
                "point_depot_id": self.point.pk,
                "lignes": [
                    {"boisson_id": self.boisson.pk, "quantite": 3}
                ],
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data["affectation"])
        self.assertEqual(response.data["montant"], 9000)

    def test_agent_ne_voit_que_ses_depots(self):
        demande, affectation = self._demande_prete()
        autre_demande, autre_affectation = self._demande_prete(
            agent=self.other_agent,
            point=self.other_point,
        )
        DepotService.enregistrer(
            agent_user=self.agent_user,
            affectation_id=affectation.pk,
            lignes=[
                {
                    "ligne_demande_id": demande.lignes.first().pk,
                    "quantite": 2,
                }
            ],
        )
        DepotService.enregistrer(
            agent_user=self.other_agent_user,
            affectation_id=autre_affectation.pk,
            lignes=[
                {
                    "ligne_demande_id": autre_demande.lignes.first().pk,
                    "quantite": 2,
                }
            ],
        )

        self.client.force_authenticate(user=self.agent_user)
        response = self.client.get("/api/v1/depots/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in response.data["results"]]
        self.assertEqual(ids, [Depot.objects.filter(agent=self.agent).first().id])

    def test_client_voit_les_depots_de_ses_points(self):
        demande, affectation = self._demande_prete()
        self._demande_prete(agent=self.other_agent, point=self.other_point)
        DepotService.enregistrer(
            agent_user=self.agent_user,
            affectation_id=affectation.pk,
            lignes=[
                {
                    "ligne_demande_id": demande.lignes.first().pk,
                    "quantite": 2,
                }
            ],
        )

        self.client.force_authenticate(user=self.client_user)
        response = self.client.get("/api/v1/depots/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["point_depot"]["id"],
            self.point.pk,
        )

    def test_filtre_par_demande(self):
        demande, affectation = self._demande_prete()
        autre_demande, autre_affectation = self._demande_prete(
            agent=self.other_agent,
            point=self.other_point,
        )
        depot = DepotService.enregistrer(
            agent_user=self.agent_user,
            affectation_id=affectation.pk,
            lignes=[
                {
                    "ligne_demande_id": demande.lignes.first().pk,
                    "quantite": 2,
                }
            ],
        )
        DepotService.enregistrer(
            agent_user=self.other_agent_user,
            affectation_id=autre_affectation.pk,
            lignes=[
                {
                    "ligne_demande_id": autre_demande.lignes.first().pk,
                    "quantite": 2,
                }
            ],
        )

        self.client.force_authenticate(user=self.responsable)
        response = self.client.get(f"/api/v1/depots/?demande={demande.pk}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in response.data["results"]]
        self.assertEqual(ids, [depot.pk])


class PaiementApiTests(DepotApiBaseTestCase):
    def _depot(self):
        demande, affectation = self._demande_prete()
        depot = DepotService.enregistrer(
            agent_user=self.agent_user,
            affectation_id=affectation.pk,
            lignes=[
                {
                    "ligne_demande_id": demande.lignes.first().pk,
                    "quantite": 8,
                }
            ],
        )
        return depot

    def test_paiement_partiel_puis_depassement(self):
        depot = self._depot()
        self.client.force_authenticate(user=self.agent_user)

        response = self.client.post(
            f"/api/v1/depots/{depot.pk}/paiements/",
            {"montant": 20000, "mode": "ESPECES"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["montant"], 20000)

        response = self.client.post(
            f"/api/v1/depots/{depot.pk}/paiements/",
            {"montant": 5000, "mode": "ESPECES"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Paiement.objects.count(), 1)

        depot.refresh_from_db()
        self.assertEqual(depot.reste_a_payer, 4000)

    def test_paiement_par_un_autre_agent_refuse(self):
        depot = self._depot()
        self.client.force_authenticate(user=self.other_agent_user)
        response = self.client.post(
            f"/api/v1/depots/{depot.pk}/paiements/",
            {"montant": 1000},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(Paiement.objects.count(), 0)

    def test_idempotence_depot(self):
        demande, affectation = self._demande_prete()
        self.client.force_authenticate(user=self.agent_user)
        payload = self._payload_depot(demande, affectation)
        entetes = {"HTTP_IDEMPOTENCY_KEY": "depot-cle-1"}

        premier = self.client.post(
            "/api/v1/depots/", payload, format="json", **entetes
        )
        second = self.client.post(
            "/api/v1/depots/", payload, format="json", **entetes
        )

        self.assertEqual(premier.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second["Idempotent-Replayed"], "true")
        self.assertEqual(Depot.objects.count(), 1)

    def test_idempotence_depot_conflit_de_contenu(self):
        demande, affectation = self._demande_prete()
        self.client.force_authenticate(user=self.agent_user)
        entetes = {"HTTP_IDEMPOTENCY_KEY": "depot-cle-2"}

        self.client.post(
            "/api/v1/depots/",
            self._payload_depot(demande, affectation, quantite=2),
            format="json",
            **entetes,
        )
        response = self.client.post(
            "/api/v1/depots/",
            self._payload_depot(demande, affectation, quantite=3),
            format="json",
            **entetes,
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(Depot.objects.count(), 1)

    def test_idempotence_paiement(self):
        depot = self._depot()
        self.client.force_authenticate(user=self.agent_user)
        entetes = {"HTTP_IDEMPOTENCY_KEY": "paiement-cle-1"}
        payload = {"montant": 20000, "mode": "ESPECES"}

        premier = self.client.post(
            f"/api/v1/depots/{depot.pk}/paiements/",
            payload,
            format="json",
            **entetes,
        )
        second = self.client.post(
            f"/api/v1/depots/{depot.pk}/paiements/",
            payload,
            format="json",
            **entetes,
        )

        self.assertEqual(premier.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second.status_code, status.HTTP_201_CREATED)
        self.assertEqual(second["Idempotent-Replayed"], "true")
        self.assertEqual(Paiement.objects.count(), 1)
