from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from accounts.models import Agent, Client, User
from audit.models import JournalAudit
from catalogue.models import Boisson, PointDepot
from livraisons.models import Depot, Paiement

from .models import Demande


class ChargerDemoTests(TestCase):
    def _charger(self):
        call_command("charger_demo", stdout=StringIO())

    def test_cree_le_jeu_de_demonstration(self):
        self._charger()

        self.assertTrue(User.objects.filter(username="demo_responsable").exists())
        self.assertTrue(User.objects.filter(username="demo_client").exists())
        self.assertEqual(
            Agent.objects.filter(
                user__username__in=["demo_agent1", "demo_agent2"]
            ).count(),
            2,
        )
        self.assertTrue(Client.objects.filter(user__username="demo_client").exists())
        self.assertGreaterEqual(Boisson.objects.count(), 5)
        self.assertGreaterEqual(PointDepot.objects.count(), 3)
        self.assertGreaterEqual(Demande.objects.count(), 4)
        self.assertGreaterEqual(Depot.objects.count(), 3)
        self.assertGreaterEqual(Paiement.objects.count(), 3)
        self.assertTrue(JournalAudit.objects.exists())

        statuts = set(Demande.objects.values_list("statut", flat=True))
        self.assertIn(Demande.Statut.SOUMISE, statuts)
        self.assertIn(Demande.Statut.AFFECTEE, statuts)
        self.assertIn(Demande.Statut.PARTIELLE, statuts)
        self.assertIn(Demande.Statut.LIVREE, statuts)

    def test_commande_idempotente(self):
        self._charger()
        comptes = User.objects.count()
        demandes = Demande.objects.count()
        depots = Depot.objects.count()
        paiements = Paiement.objects.count()
        boissons = Boisson.objects.count()
        points = PointDepot.objects.count()

        self._charger()

        self.assertEqual(User.objects.count(), comptes)
        self.assertEqual(Demande.objects.count(), demandes)
        self.assertEqual(Depot.objects.count(), depots)
        self.assertEqual(Paiement.objects.count(), paiements)
        self.assertEqual(Boisson.objects.count(), boissons)
        self.assertEqual(PointDepot.objects.count(), points)
