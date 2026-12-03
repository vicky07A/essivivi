from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import Agent, Client, User
from catalogue.models import Boisson, PointDepot
from livraisons.models import Depot, LigneDepot, Paiement

from .services import RapportService


class RapportBaseTestCase(TestCase):
    def setUp(self):
        self.responsable = User.objects.create_user(
            username="resp1",
            password="MotDePasse!2026",
            role=User.Role.RESPONSABLE,
        )
        self.client_user = User.objects.create_user(
            username="client1",
            password="MotDePasse!2026",
            role=User.Role.CLIENT,
        )
        self.client_profile = Client.objects.create(
            user=self.client_user, raison_sociale="Client Un"
        )
        self.point_a = PointDepot.objects.create(
            client=self.client_profile,
            nom="Bar A",
            adresse="Lomé",
            latitude=Decimal("6.131944"),
            longitude=Decimal("1.222778"),
        )
        self.point_b = PointDepot.objects.create(
            client=self.client_profile,
            nom="Bar B",
            adresse="Lomé",
            latitude=Decimal("6.140000"),
            longitude=Decimal("1.230000"),
        )
        self.boisson_a = Boisson.objects.create(
            code="B001",
            nom="Bière",
            unite_vente="casier",
            prix_unitaire=3000,
        )
        self.boisson_b = Boisson.objects.create(
            code="B002",
            nom="Soda",
            unite_vente="casier",
            prix_unitaire=1000,
        )
        self.agent_user_1 = User.objects.create_user(
            username="agent1",
            password="MotDePasse!2026",
            role=User.Role.AGENT,
        )
        self.agent_1 = Agent.objects.create(
            user=self.agent_user_1, matricule="AG-001"
        )
        self.agent_user_2 = User.objects.create_user(
            username="agent2",
            password="MotDePasse!2026",
            role=User.Role.AGENT,
        )
        self.agent_2 = Agent.objects.create(
            user=self.agent_user_2, matricule="AG-002"
        )

        maintenant = timezone.now()
        self.depot_1 = self._depot(
            point=self.point_a,
            agent=self.agent_1,
            boisson=self.boisson_a,
            quantite=10,
            prix=3000,
            date=maintenant,
        )
        self.depot_2 = self._depot(
            point=self.point_b,
            agent=self.agent_2,
            boisson=self.boisson_b,
            quantite=20,
            prix=1000,
            date=maintenant - timedelta(days=1),
        )
        self.depot_3 = self._depot(
            point=self.point_a,
            agent=self.agent_1,
            boisson=self.boisson_a,
            quantite=2,
            prix=3000,
            date=maintenant - timedelta(days=10),
        )
        self._paiement(self.depot_1, self.agent_1, 20000, maintenant)
        self._paiement(
            self.depot_2,
            self.agent_2,
            5000,
            maintenant - timedelta(days=1),
        )
        self._paiement(
            self.depot_3,
            self.agent_1,
            6000,
            maintenant - timedelta(days=10),
        )

    def _depot(self, *, point, agent, boisson, quantite, prix, date):
        depot = Depot.objects.create(
            point_depot=point,
            agent=agent,
            date_depot=date,
        )
        LigneDepot.objects.create(
            depot=depot,
            boisson=boisson,
            quantite=quantite,
            prix_unitaire=prix,
        )
        return depot

    def _paiement(self, depot, agent, montant, date):
        return Paiement.objects.create(
            depot=depot,
            agent=agent,
            montant=montant,
            date_encaissement=date,
        )


class RapportServiceTests(RapportBaseTestCase):
    def test_resume_global(self):
        rapport = RapportService.generer()

        self.assertEqual(rapport["resume"]["nombre_depots"], 3)
        self.assertEqual(rapport["resume"]["quantite_totale"], 32)
        self.assertEqual(rapport["resume"]["chiffre_affaires"], 56000)
        self.assertEqual(rapport["resume"]["encaissements"], 31000)
        self.assertEqual(rapport["resume"]["reste_a_payer"], 25000)

    def test_quantites_par_boisson(self):
        rapport = RapportService.generer()

        lignes = {
            ligne["boisson__nom"]: ligne
            for ligne in rapport["quantites_par_boisson"]
        }
        self.assertEqual(lignes["Bière"]["quantite_livree"], 12)
        self.assertEqual(lignes["Bière"]["montant"], 36000)
        self.assertEqual(lignes["Soda"]["quantite_livree"], 20)
        self.assertEqual(lignes["Soda"]["montant"], 20000)

    def test_classement_des_points(self):
        rapport = RapportService.generer()

        self.assertEqual(rapport["points"][0]["point_depot__nom"], "Bar A")
        self.assertEqual(rapport["points"][0]["montant"], 36000)
        self.assertEqual(rapport["points"][1]["point_depot__nom"], "Bar B")

    def test_filtre_periode_sur_les_depots_et_paiements(self):
        aujourdhui = timezone.localdate()
        rapport = RapportService.generer(
            date_debut=aujourdhui,
            date_fin=aujourdhui,
        )

        self.assertEqual(rapport["resume"]["nombre_depots"], 1)
        self.assertEqual(rapport["resume"]["chiffre_affaires"], 30000)
        self.assertEqual(rapport["resume"]["encaissements"], 20000)
        self.assertEqual(rapport["resume"]["reste_a_payer"], 10000)

    def test_filtre_agent(self):
        rapport = RapportService.generer(agent_id=self.agent_1.pk)

        self.assertEqual(rapport["resume"]["nombre_depots"], 2)
        self.assertEqual(rapport["resume"]["chiffre_affaires"], 36000)
        self.assertEqual(rapport["resume"]["encaissements"], 26000)
        self.assertEqual(rapport["resume"]["reste_a_payer"], 10000)
        self.assertEqual(rapport["agents"][0]["matricule"], "AG-001")

    def test_filtre_point(self):
        rapport = RapportService.generer(point_depot_id=self.point_b.pk)

        self.assertEqual(rapport["resume"]["nombre_depots"], 1)
        self.assertEqual(rapport["resume"]["chiffre_affaires"], 20000)
        self.assertEqual(rapport["resume"]["encaissements"], 5000)
        self.assertEqual(rapport["resume"]["reste_a_payer"], 15000)

    def test_dates_inversees_acceptees(self):
        aujourdhui = timezone.localdate()
        rapport = RapportService.generer(
            date_debut=aujourdhui,
            date_fin=aujourdhui - timedelta(days=1),
        )

        self.assertEqual(rapport["resume"]["nombre_depots"], 2)


class RapportWebTests(RapportBaseTestCase):
    def test_page_rapport_accessible_au_responsable(self):
        self.client.force_login(self.responsable)
        response = self.client.get("/responsable/rapport/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Rapport des ventes")
        self.assertContains(response, "56000 F")
        self.assertEqual(
            response.context["rapport"]["resume"]["chiffre_affaires"],
            56000,
        )

    def test_page_rapport_filtre_par_agent(self):
        self.client.force_login(self.responsable)
        response = self.client.get(
            "/responsable/rapport/",
            {"agent": self.agent_1.pk},
        )

        self.assertEqual(
            response.context["rapport"]["resume"]["chiffre_affaires"],
            36000,
        )


class RapportApiTests(RapportBaseTestCase):
    def test_api_rapport_pour_responsable(self):
        client = APIClient()
        client.force_authenticate(self.responsable)
        response = client.get("/api/v1/rapports/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["resume"]["chiffre_affaires"], 56000)
        self.assertEqual(response.data["resume"]["encaissements"], 31000)

    def test_api_rapport_refusee_pour_client(self):
        client = APIClient()
        client.force_authenticate(self.client_user)
        response = client.get("/api/v1/rapports/")

        self.assertEqual(response.status_code, 403)
