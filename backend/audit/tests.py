from decimal import Decimal

from django.test import RequestFactory, TestCase

from accounts.models import Agent, Client, User
from catalogue.models import Boisson, PointDepot
from commandes.services import DemandeService

from .models import JournalAudit
from .services import enregistrer


class AuditServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="resp1",
            password="MotDePasse!2026",
            role=User.Role.RESPONSABLE,
        )

    def test_enregistre_objet_et_adresse_ip(self):
        boisson = Boisson.objects.create(
            code="B001",
            nom="Bière",
            unite_vente="casier",
            prix_unitaire=3000,
        )
        request = RequestFactory().post("/")
        request.META["REMOTE_ADDR"] = "192.0.2.10"

        entree = enregistrer(
            action=JournalAudit.Action.CREATION_BOISSON,
            auteur=self.user,
            objet=boisson,
            metadonnees={"nom": boisson.nom},
            request=request,
        )

        self.assertEqual(entree.auteur, self.user)
        self.assertEqual(entree.objet_type, "boisson")
        self.assertEqual(entree.objet_id, str(boisson.pk))
        self.assertEqual(entree.adresse_ip, "192.0.2.10")
        self.assertEqual(entree.metadonnees, {"nom": "Bière"})

    def test_metadonnees_sensibles_retirees(self):
        entree = enregistrer(
            action=JournalAudit.Action.CONNEXION,
            auteur=self.user,
            metadonnees={
                "username": "resp1",
                "password": "secret",
                "token": "abc",
                "nested": {"otp": "123456", "secret_totp": "x", "ok": 1},
            },
        )

        self.assertEqual(entree.metadonnees["username"], "resp1")
        self.assertNotIn("password", entree.metadonnees)
        self.assertNotIn("token", entree.metadonnees)
        self.assertEqual(entree.metadonnees["nested"], {"ok": 1})

    def test_ip_invalide_ignoree(self):
        request = RequestFactory().post("/")
        request.META["REMOTE_ADDR"] = "invalide"

        entree = enregistrer(
            action=JournalAudit.Action.CONNEXION,
            auteur=self.user,
            request=request,
        )

        self.assertIsNone(entree.adresse_ip)


class AuditIntegrationTests(TestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            username="client1",
            password="MotDePasse!2026",
            role=User.Role.CLIENT,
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
            username="agent1",
            password="MotDePasse!2026",
            role=User.Role.AGENT,
        )
        self.agent = Agent.objects.create(
            user=self.agent_user, matricule="AG-001"
        )
        self.responsable = User.objects.create_user(
            username="resp1",
            password="MotDePasse!2026",
            role=User.Role.RESPONSABLE,
        )

    def test_transitions_de_demande_auditees(self):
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
        DemandeService.demarrer(
            demande_id=demande.pk,
            agent_user=self.agent_user,
        )

        actions = list(
            JournalAudit.objects.filter(objet_type="demande").values_list(
                "action", flat=True
            )
        )
        self.assertIn(JournalAudit.Action.SOUMISSION_DEMANDE, actions)
        self.assertIn(JournalAudit.Action.AFFECTATION_DEMANDE, actions)
        self.assertIn(JournalAudit.Action.DEMARRAGE_DEMANDE, actions)
        self.assertEqual(
            JournalAudit.objects.filter(
                action=JournalAudit.Action.AFFECTATION_DEMANDE
            ).first().auteur,
            self.responsable,
        )
