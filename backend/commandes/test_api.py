from decimal import Decimal

from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import Agent, Client, User
from catalogue.models import Boisson, PointDepot

from .models import Demande
from .services import DemandeService


class ApiBaseTestCase(APITestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            username="client1",
            password="MotDePasse!2026",
            role=User.Role.CLIENT,
        )
        self.other_client_user = User.objects.create_user(
            username="client2",
            password="MotDePasse!2026",
            role=User.Role.CLIENT,
        )
        self.client_profile = Client.objects.create(
            user=self.client_user, raison_sociale="Client Un"
        )
        self.other_client = Client.objects.create(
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
            client=self.other_client,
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
        self.inactive_boisson = Boisson.objects.create(
            code="B999",
            nom="Ancienne",
            unite_vente="casier",
            prix_unitaire=1000,
            actif=False,
        )
        self.agent_user = User.objects.create_user(
            username="agent1",
            password="MotDePasse!2026",
            role=User.Role.AGENT,
        )
        self.agent = Agent.objects.create(user=self.agent_user, matricule="AG-001")
        self.other_agent_user = User.objects.create_user(
            username="agent2",
            password="MotDePasse!2026",
            role=User.Role.AGENT,
        )
        self.other_agent = Agent.objects.create(
            user=self.other_agent_user, matricule="AG-002"
        )
        self.responsable = User.objects.create_user(
            username="resp1",
            password="MotDePasse!2026",
            role=User.Role.RESPONSABLE,
        )

    def _demande(self, point=None):
        return DemandeService.soumettre(
            user=(point or self.point).client.user,
            point_depot_id=(point or self.point).pk,
            lignes=[{"boisson": self.boisson, "quantite": 10}],
        )

    def _affecter(self, demande, agent=None):
        return DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=(agent or self.agent).pk,
            responsable=self.responsable,
        )


class AuthRequiredTests(ApiBaseTestCase):
    def test_boissons_requires_auth(self):
        response = self.client.get("/api/v1/boissons/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class CatalogueApiTests(ApiBaseTestCase):
    def test_client_ne_voit_que_ses_points(self):
        self.client.force_authenticate(user=self.client_user)
        response = self.client.get("/api/v1/points-depot/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in response.data["results"]]
        self.assertEqual(ids, [self.point.id])

    def test_client_ne_peut_pas_voir_le_point_d_un_autre(self):
        self.client.force_authenticate(user=self.client_user)
        response = self.client.get(f"/api/v1/points-depot/{self.other_point.id}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_catalogue_boissons_actives_seulement(self):
        self.client.force_authenticate(user=self.client_user)
        response = self.client.get("/api/v1/boissons/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in response.data["results"]]
        self.assertIn(self.boisson.id, ids)
        self.assertNotIn(self.inactive_boisson.id, ids)


class DemandeApiTests(ApiBaseTestCase):
    def test_client_cree_une_demande(self):
        self.client.force_authenticate(user=self.client_user)
        response = self.client.post(
            "/api/v1/demandes/",
            {
                "point_depot_id": self.point.id,
                "lignes": [{"boisson_id": self.boisson.id, "quantite": 10}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["statut"], Demande.Statut.SOUMISE)
        self.assertEqual(response.data["lignes"][0]["prix_unitaire"], 3000)

    def test_client_ne_peut_pas_utiliser_le_point_d_un_autre(self):
        self.client.force_authenticate(user=self.client_user)
        response = self.client.post(
            "/api/v1/demandes/",
            {
                "point_depot_id": self.other_point.id,
                "lignes": [{"boisson_id": self.boisson.id, "quantite": 1}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_boisson_en_double_refusee(self):
        self.client.force_authenticate(user=self.client_user)
        response = self.client.post(
            "/api/v1/demandes/",
            {
                "point_depot_id": self.point.id,
                "lignes": [
                    {"boisson_id": self.boisson.id, "quantite": 1},
                    {"boisson_id": self.boisson.id, "quantite": 2},
                ],
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_client_ne_voit_que_ses_demandes(self):
        self._demande()
        self._demande(point=self.other_point)
        self.client.force_authenticate(user=self.client_user)
        response = self.client.get("/api/v1/demandes/")
        self.assertEqual(response.data["count"], 1)

    def test_client_detail_demande_d_un_autre_est_404(self):
        autre = self._demande(point=self.other_point)
        self.client.force_authenticate(user=self.client_user)
        response = self.client.get(f"/api/v1/demandes/{autre.id}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_responsable_voit_toutes_les_demandes(self):
        self._demande()
        self._demande(point=self.other_point)
        self.client.force_authenticate(user=self.responsable)
        response = self.client.get("/api/v1/demandes/")
        self.assertEqual(response.data["count"], 2)

    def test_agent_ne_voit_que_ses_missions(self):
        a = self._demande()
        b = self._demande(point=self.other_point)
        self._affecter(a, agent=self.agent)
        self._affecter(b, agent=self.other_agent)
        self.client.force_authenticate(user=self.agent_user)
        response = self.client.get("/api/v1/demandes/")
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["id"], a.id)

    def test_client_annule_sa_demande(self):
        demande = self._demande()
        self.client.force_authenticate(user=self.client_user)
        response = self.client.post(
            f"/api/v1/demandes/{demande.id}/annuler/", {}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["statut"], Demande.Statut.ANNULEE)

    def test_responsable_affecte_la_demande(self):
        demande = self._demande()
        self.client.force_authenticate(user=self.responsable)
        response = self.client.post(
            f"/api/v1/demandes/{demande.id}/affecter/",
            {"agent_id": self.agent.id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["statut"], Demande.Statut.AFFECTEE)
        self.assertEqual(
            response.data["affectation_active"]["agent_id"], self.agent.id
        )

    def test_client_ne_peut_pas_affecter(self):
        demande = self._demande()
        self.client.force_authenticate(user=self.client_user)
        response = self.client.post(
            f"/api/v1/demandes/{demande.id}/affecter/",
            {"agent_id": self.agent.id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_agent_affecte_demarre(self):
        demande = self._affecter(self._demande())
        self.client.force_authenticate(user=self.agent_user)
        response = self.client.post(
            f"/api/v1/demandes/{demande.id}/demarrer/", {}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["statut"], Demande.Statut.EN_LIVRAISON)

    def test_agent_non_affecte_ne_voit_pas_la_mission(self):
        demande = self._affecter(self._demande())
        self.client.force_authenticate(user=self.other_agent_user)
        response = self.client.post(
            f"/api/v1/demandes/{demande.id}/demarrer/", {}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_affectation_apres_depart_conflit(self):
        demande = self._affecter(self._demande())
        DemandeService.demarrer(demande_id=demande.pk, agent_user=self.agent_user)
        self.client.force_authenticate(user=self.responsable)
        response = self.client.post(
            f"/api/v1/demandes/{demande.id}/affecter/",
            {"agent_id": self.agent.id},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_cloture_partielle_par_responsable(self):
        demande = self._demande()
        Demande.objects.filter(pk=demande.pk).update(
            statut=Demande.Statut.PARTIELLE
        )
        self.client.force_authenticate(user=self.responsable)
        response = self.client.post(
            f"/api/v1/demandes/{demande.id}/cloturer_partiel/",
            {"motif": "Solde non livrable"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data["statut"], Demande.Statut.CLOTUREE_PARTIELLE
        )
