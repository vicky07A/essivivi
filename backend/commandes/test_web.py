from decimal import Decimal

from django.test import TestCase
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.models import Agent, Client, User
from accounts.provisioning import create_account
from catalogue.models import Boisson, PointDepot
from livraisons.services import DepotService

from .models import Demande
from .services import DemandeService

PASSWORD = "MotDePasse!2026"


class WebBaseTestCase(TestCase):
    def setUp(self):
        self.responsable = User.objects.create_user(
            username="resp1",
            password=PASSWORD,
            role=User.Role.RESPONSABLE,
        )
        self.responsable_device = TOTPDevice.objects.create(
            user=self.responsable, name="default", confirmed=True
        )
        self.responsable_static = StaticDevice.objects.create(
            user=self.responsable, name="secours", confirmed=True
        )
        self.responsable_backup = self.responsable_static.token_set.create(
            token=StaticToken.random_token()
        )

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
            code="B001", nom="Bière", unite_vente="casier", prix_unitaire=3000
        )
        self.agent_user = User.objects.create_user(
            username="agent1", password=PASSWORD, role=User.Role.AGENT
        )
        self.agent = Agent.objects.create(user=self.agent_user, matricule="AG-001")

    def _demande(self):
        return DemandeService.soumettre(
            user=self.client_user,
            point_depot_id=self.point.pk,
            lignes=[{"boisson": self.boisson, "quantite": 10}],
        )


class WebAuthTests(WebBaseTestCase):
    def test_acces_anonyme_redirige_vers_connexion(self):
        response = self.client.get("/responsable/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/responsable/connexion/", response["Location"])

    def test_page_connexion(self):
        response = self.client.get("/responsable/connexion/")
        self.assertEqual(response.status_code, 200)

    def test_mauvais_mot_de_passe_refuse(self):
        response = self.client.post(
            "/responsable/connexion/",
            {"username": "resp1", "password": "mauvais"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_connexion_demande_le_code_2fa(self):
        response = self.client.post(
            "/responsable/connexion/",
            {"username": "resp1", "password": PASSWORD},
        )
        self.assertRedirects(response, "/responsable/connexion/otp/")
        self.assertEqual(
            self.client.session["2fa_user_id"], self.responsable.pk
        )
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_otp_valide_connecte_le_responsable(self):
        self.client.post(
            "/responsable/connexion/",
            {"username": "resp1", "password": PASSWORD},
        )
        response = self.client.post(
            "/responsable/connexion/otp/",
            {"otp": self.responsable_backup.token},
        )
        self.assertRedirects(response, "/responsable/")
        self.assertEqual(
            self.client.session["_auth_user_id"], str(self.responsable.pk)
        )

    def test_client_ne_peut_pas_se_connecter_au_web(self):
        response = self.client.post(
            "/responsable/connexion/",
            {"username": "client1", "password": PASSWORD},
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("2fa_user_id", self.client.session)


class WebPermissionTests(WebBaseTestCase):
    def test_client_recoit_403(self):
        self.client.force_login(self.client_user)
        response = self.client.get("/responsable/")
        self.assertEqual(response.status_code, 403)


class WebDashboardTests(WebBaseTestCase):
    def test_dashboard_liste_les_demandes(self):
        demande = self._demande()
        self.client.force_login(self.responsable)
        response = self.client.get("/responsable/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, demande.reference)

    def test_affectation_depuis_le_web(self):
        demande = self._demande()
        self.client.force_login(self.responsable)
        response = self.client.post(
            f"/responsable/demandes/{demande.pk}/affecter/",
            {"agent_id": self.agent.pk},
        )
        self.assertRedirects(
            response, f"/responsable/demandes/{demande.pk}/"
        )
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.AFFECTEE)

    def test_annulation_depuis_le_web(self):
        demande = self._demande()
        self.client.force_login(self.responsable)
        response = self.client.post(
            f"/responsable/demandes/{demande.pk}/annuler/",
            {"motif": "Client injoignable"},
        )
        self.assertRedirects(
            response, f"/responsable/demandes/{demande.pk}/"
        )
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.ANNULEE)

    def test_detail_affiche_les_depots_et_encaissements(self):
        demande = self._demande()
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=self.agent.pk,
            responsable=self.responsable,
        )
        DemandeService.demarrer(
            demande_id=demande.pk,
            agent_user=self.agent_user,
        )
        DepotService.enregistrer(
            agent_user=self.agent_user,
            affectation_id=demande.affectations.get(date_fin__isnull=True).pk,
            lignes=[
                {
                    "ligne_demande_id": demande.lignes.first().pk,
                    "quantite": 8,
                }
            ],
        )

        self.client.force_login(self.responsable)
        response = self.client.get(f"/responsable/demandes/{demande.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dépôts et encaissements")
        self.assertContains(response, "24000 F")

    def test_annulation_apres_depot_refusee(self):
        demande = self._demande()
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=self.agent.pk,
            responsable=self.responsable,
        )
        DemandeService.demarrer(
            demande_id=demande.pk,
            agent_user=self.agent_user,
        )
        DepotService.enregistrer(
            agent_user=self.agent_user,
            affectation_id=demande.affectations.get(date_fin__isnull=True).pk,
            lignes=[
                {
                    "ligne_demande_id": demande.lignes.first().pk,
                    "quantite": 5,
                }
            ],
        )

        self.client.force_login(self.responsable)
        response = self.client.post(
            f"/responsable/demandes/{demande.pk}/annuler/",
            {"motif": "Trop tard"},
        )
        self.assertRedirects(
            response, f"/responsable/demandes/{demande.pk}/"
        )
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.PARTIELLE)


class WebReferentielTests(WebBaseTestCase):
    def test_creation_boisson(self):
        self.client.force_login(self.responsable)
        response = self.client.post(
            "/responsable/boissons/nouveau/",
            {
                "code": "B002",
                "nom": "Soda",
                "type": "sucrerie",
                "unite_vente": "casier",
                "prix_unitaire": "2500",
                "actif": "on",
            },
        )
        self.assertRedirects(response, "/responsable/boissons/")
        self.assertTrue(Boisson.objects.filter(code="B002").exists())

    def test_creation_point(self):
        self.client.force_login(self.responsable)
        response = self.client.post(
            "/responsable/points/nouveau/",
            {
                "client": self.client_profile.pk,
                "nom": "Cafétéria",
                "type": "CAFETERIA",
                "adresse": "Lomé",
                "latitude": "6.130000",
                "longitude": "1.220000",
                "actif": "on",
            },
        )
        self.assertRedirects(response, "/responsable/points/")
        self.assertTrue(PointDepot.objects.filter(nom="Cafétéria").exists())

    def test_creation_compte_client_avec_totp(self):
        self.client.force_login(self.responsable)
        response = self.client.post(
            "/responsable/comptes/nouveau/",
            {
                "username": "client2",
                "password": PASSWORD,
                "password_confirm": PASSWORD,
                "first_name": "Deux",
                "last_name": "Client",
                "email": "client2@example.com",
                "role": "CLIENT",
                "matricule": "",
                "raison_sociale": "Client Deux",
                "telephone": "90000000",
                "adresse": "Lomé",
            },
        )
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(username="client2")
        self.assertTrue(Client.objects.filter(user=user).exists())
        self.assertTrue(TOTPDevice.objects.filter(user=user, confirmed=True).exists())

    def test_desactivation_compte(self):
        self.client.force_login(self.responsable)
        response = self.client.post(
            f"/responsable/comptes/{self.agent_user.pk}/basculer/"
        )
        self.assertRedirects(response, "/responsable/comptes/")
        self.agent_user.refresh_from_db()
        self.assertFalse(self.agent_user.is_active)

    def test_creation_compte_via_provisioning(self):
        user, device, codes = create_account(
            username="agent2",
            password=PASSWORD,
            role=User.Role.AGENT,
            matricule="AG-002",
        )
        self.assertEqual(user.role, User.Role.AGENT)
        self.assertTrue(device.confirmed)
        self.assertEqual(len(codes), 10)
