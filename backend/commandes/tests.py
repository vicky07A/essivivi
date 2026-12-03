from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from accounts.models import Agent, Client, User
from catalogue.models import Boisson, PointDepot

from .models import Affectation, Demande, EvenementDemande, LigneDemande


class CommandesBaseTestCase(TestCase):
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

    def _demande(self):
        return Demande.objects.create(
            point_depot=self.point, commentaire="Livraison matin"
        )


class DemandeTests(CommandesBaseTestCase):
    def test_reference_generee_unique(self):
        d1 = self._demande()
        d2 = self._demande()
        self.assertTrue(d1.reference.startswith("DEM-"))
        self.assertNotEqual(d1.reference, d2.reference)

    def test_statut_initial_et_client(self):
        demande = self._demande()
        self.assertEqual(demande.statut, Demande.Statut.SOUMISE)
        self.assertEqual(demande.client, self.client_profile)


class LigneDemandeTests(CommandesBaseTestCase):
    def test_boisson_unique_par_demande(self):
        demande = self._demande()
        LigneDemande.objects.create(
            demande=demande,
            boisson=self.boisson,
            quantite=10,
            prix_unitaire=3000,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                LigneDemande.objects.create(
                    demande=demande,
                    boisson=self.boisson,
                    quantite=5,
                    prix_unitaire=3000,
                )

    def test_quantite_strictement_positive(self):
        demande = self._demande()
        ligne = LigneDemande(
            demande=demande,
            boisson=self.boisson,
            quantite=0,
            prix_unitaire=3000,
        )
        with self.assertRaises(ValidationError):
            ligne.full_clean()

    def test_prix_negatif_refuse(self):
        demande = self._demande()
        ligne = LigneDemande(
            demande=demande,
            boisson=self.boisson,
            quantite=1,
            prix_unitaire=-1,
        )
        with self.assertRaises(ValidationError):
            ligne.full_clean()


class AffectationTests(CommandesBaseTestCase):
    def test_une_seule_affectation_ouverte(self):
        demande = self._demande()
        Affectation.objects.create(
            demande=demande,
            agent=self.agent,
            responsable=self.responsable,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Affectation.objects.create(
                    demande=demande,
                    agent=self.agent,
                    responsable=self.responsable,
                )

    def test_reaffectation_apres_cloture(self):
        demande = self._demande()
        premiere = Affectation.objects.create(
            demande=demande,
            agent=self.agent,
            responsable=self.responsable,
        )
        premiere.date_fin = timezone.now()
        premiere.motif = "Réaffectation"
        premiere.save(update_fields=["date_fin", "motif"])

        seconde = Affectation.objects.create(
            demande=demande,
            agent=self.agent,
            responsable=self.responsable,
        )
        self.assertIsNotNone(seconde.pk)
        self.assertEqual(demande.affectations.count(), 2)


class EvenementDemandeTests(CommandesBaseTestCase):
    def test_evenement_enregistre(self):
        demande = self._demande()
        evenement = EvenementDemande.objects.create(
            demande=demande,
            utilisateur=self.responsable,
            etat_precedent=Demande.Statut.SOUMISE,
            nouvel_etat=Demande.Statut.AFFECTEE,
            motif="Première affectation",
        )
        self.assertEqual(evenement.nouvel_etat, Demande.Statut.AFFECTEE)
        self.assertEqual(demande.evenements.count(), 1)
