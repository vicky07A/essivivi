from decimal import Decimal

from django.test import TestCase

from accounts.models import Agent, Client, User
from catalogue.models import Boisson, PointDepot

from .exceptions import (
    AccesRefuse,
    AgentInvalide,
    LignesInvalides,
    MotifRequis,
    PointInvalide,
    TransitionInvalide,
)
from .models import Affectation, Demande, EvenementDemande, LigneDemande
from .services import DemandeService


class ServiceBaseTestCase(TestCase):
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
        self.agent = Agent.objects.create(user=self.agent_user, matricule="AG-001")
        self.responsable = User.objects.create_user(
            username="resp1",
            password="MotDePasse!2026",
            role=User.Role.RESPONSABLE,
        )

    def _soumettre(self):
        return DemandeService.soumettre(
            user=self.client_user,
            point_depot_id=self.point.pk,
            lignes=[{"boisson": self.boisson, "quantite": 10}],
        )


class SoumettreTests(ServiceBaseTestCase):
    def test_soumission_cree_demande_et_lignes(self):
        demande = self._soumettre()
        self.assertEqual(demande.statut, Demande.Statut.SOUMISE)
        self.assertEqual(demande.lignes.count(), 1)
        ligne = demande.lignes.first()
        self.assertEqual(ligne.quantite, 10)
        self.assertEqual(ligne.prix_unitaire, 3000)
        self.assertEqual(demande.evenements.count(), 1)

    def test_prix_fige_apres_soumission(self):
        demande = self._soumettre()
        self.boisson.prix_unitaire = 4500
        self.boisson.save(update_fields=["prix_unitaire"])
        self.assertEqual(demande.lignes.first().prix_unitaire, 3000)

    def test_point_d_un_autre_client_refuse(self):
        with self.assertRaises(AccesRefuse):
            DemandeService.soumettre(
                user=self.other_client_user,
                point_depot_id=self.point.pk,
                lignes=[{"boisson": self.boisson, "quantite": 1}],
            )

    def test_point_inactif_refuse(self):
        self.point.actif = False
        self.point.save(update_fields=["actif"])
        with self.assertRaises(PointInvalide):
            self._soumettre()

    def test_ligne_obligatoire(self):
        with self.assertRaises(LignesInvalides):
            DemandeService.soumettre(
                user=self.client_user,
                point_depot_id=self.point.pk,
                lignes=[],
            )

    def test_quantite_non_positive_refusee(self):
        with self.assertRaises(LignesInvalides):
            DemandeService.soumettre(
                user=self.client_user,
                point_depot_id=self.point.pk,
                lignes=[{"boisson": self.boisson, "quantite": 0}],
            )

    def test_boisson_en_double_refusee(self):
        with self.assertRaises(LignesInvalides):
            DemandeService.soumettre(
                user=self.client_user,
                point_depot_id=self.point.pk,
                lignes=[
                    {"boisson": self.boisson, "quantite": 1},
                    {"boisson": self.boisson, "quantite": 2},
                ],
            )

    def test_boisson_inactive_refusee(self):
        self.boisson.actif = False
        self.boisson.save(update_fields=["actif"])
        with self.assertRaises(LignesInvalides):
            self._soumettre()


class AffecterTests(ServiceBaseTestCase):
    def test_affectation_change_le_statut(self):
        demande = self._soumettre()
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=self.agent.pk,
            responsable=self.responsable,
        )
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.AFFECTEE)
        self.assertEqual(demande.affectations.count(), 1)

    def test_reaffectation_conserve_l_ancienne(self):
        demande = self._soumettre()
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=self.agent.pk,
            responsable=self.responsable,
        )
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=self.agent.pk,
            responsable=self.responsable,
            motif="Changement de tournée",
        )
        self.assertEqual(demande.affectations.count(), 2)
        open_affectations = demande.affectations.filter(date_fin__isnull=True)
        self.assertEqual(open_affectations.count(), 1)

    def test_agent_inactif_refuse(self):
        demande = self._soumettre()
        self.agent_user.is_active = False
        self.agent_user.save(update_fields=["is_active"])
        with self.assertRaises(AgentInvalide):
            DemandeService.affecter(
                demande_id=demande.pk,
                agent_id=self.agent.pk,
                responsable=self.responsable,
            )

    def test_affectation_apres_depart_refusee(self):
        demande = self._soumettre()
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=self.agent.pk,
            responsable=self.responsable,
        )
        DemandeService.demarrer(demande_id=demande.pk, agent_user=self.agent_user)
        with self.assertRaises(TransitionInvalide):
            DemandeService.affecter(
                demande_id=demande.pk,
                agent_id=self.agent.pk,
                responsable=self.responsable,
            )


class DemarrerTests(ServiceBaseTestCase):
    def test_agent_affecte_peut_demarrer(self):
        demande = self._soumettre()
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=self.agent.pk,
            responsable=self.responsable,
        )
        DemandeService.demarrer(demande_id=demande.pk, agent_user=self.agent_user)
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.EN_LIVRAISON)

    def test_autre_agent_refuse(self):
        autre_user = User.objects.create_user(
            username="agent2",
            password="MotDePasse!2026",
            role=User.Role.AGENT,
        )
        Agent.objects.create(user=autre_user, matricule="AG-002")
        demande = self._soumettre()
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=self.agent.pk,
            responsable=self.responsable,
        )
        with self.assertRaises(AccesRefuse):
            DemandeService.demarrer(demande_id=demande.pk, agent_user=autre_user)

    def test_demarrage_sans_affectation_refuse(self):
        demande = self._soumettre()
        with self.assertRaises(TransitionInvalide):
            DemandeService.demarrer(demande_id=demande.pk, agent_user=self.agent_user)


class AnnulerTests(ServiceBaseTestCase):
    def test_client_annule_sa_demande_soumise(self):
        demande = self._soumettre()
        DemandeService.annuler(demande_id=demande.pk, user=self.client_user)
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.ANNULEE)

    def test_client_ne_peut_pas_annuler_celle_d_un_autre(self):
        demande = self._soumettre()
        with self.assertRaises(AccesRefuse):
            DemandeService.annuler(demande_id=demande.pk, user=self.other_client_user)

    def test_client_ne_peut_plus_annuler_apres_affectation(self):
        demande = self._soumettre()
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=self.agent.pk,
            responsable=self.responsable,
        )
        with self.assertRaises(TransitionInvalide):
            DemandeService.annuler(demande_id=demande.pk, user=self.client_user)

    def test_responsable_annule_avec_motif(self):
        demande = self._soumettre()
        DemandeService.affecter(
            demande_id=demande.pk,
            agent_id=self.agent.pk,
            responsable=self.responsable,
        )
        DemandeService.annuler(
            demande_id=demande.pk,
            user=self.responsable,
            motif="Client injoignable",
        )
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.ANNULEE)

    def test_responsable_annulation_sans_motif_refusee(self):
        demande = self._soumettre()
        with self.assertRaises(MotifRequis):
            DemandeService.annuler(demande_id=demande.pk, user=self.responsable)

    def test_agent_ne_peut_pas_annuler(self):
        demande = self._soumettre()
        with self.assertRaises(AccesRefuse):
            DemandeService.annuler(demande_id=demande.pk, user=self.agent_user)


class CloturerPartielTests(ServiceBaseTestCase):
    def test_cloture_d_une_demande_partielle(self):
        demande = self._soumettre()
        Demande.objects.filter(pk=demande.pk).update(statut=Demande.Statut.PARTIELLE)
        DemandeService.cloturer_partiel(
            demande_id=demande.pk,
            responsable=self.responsable,
            motif="Solde non livrable",
        )
        demande.refresh_from_db()
        self.assertEqual(demande.statut, Demande.Statut.CLOTUREE_PARTIELLE)

    def test_cloture_sans_motif_refusee(self):
        demande = self._soumettre()
        Demande.objects.filter(pk=demande.pk).update(statut=Demande.Statut.PARTIELLE)
        with self.assertRaises(MotifRequis):
            DemandeService.cloturer_partiel(
                demande_id=demande.pk,
                responsable=self.responsable,
                motif="   ",
            )

    def test_cloture_statut_invalide_refusee(self):
        demande = self._soumettre()
        with self.assertRaises(TransitionInvalide):
            DemandeService.cloturer_partiel(
                demande_id=demande.pk,
                responsable=self.responsable,
                motif="Test",
            )
