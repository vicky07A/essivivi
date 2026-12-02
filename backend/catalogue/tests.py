from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from accounts.models import Client, User

from .models import Boisson, PointDepot


class BoissonTests(TestCase):
    def test_code_unique(self):
        Boisson.objects.create(
            code="B001", nom="Bière", unite_vente="casier", prix_unitaire=3000
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Boisson.objects.create(
                    code="B001", nom="Autre", unite_vente="casier", prix_unitaire=1000
                )

    def test_prix_nul_accepte(self):
        boisson = Boisson.objects.create(
            code="OFFERT", nom="Échantillon", unite_vente="pièce", prix_unitaire=0
        )
        self.assertEqual(boisson.prix_unitaire, 0)
        self.assertTrue(boisson.actif)

    def test_prix_negatif_refuse(self):
        boisson = Boisson(
            code="NEG", nom="Négatif", unite_vente="pièce", prix_unitaire=-1
        )
        with self.assertRaises(ValidationError):
            boisson.full_clean()


class PointDepotTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="client1",
            password="MotDePasse!2026",
            role=User.Role.CLIENT,
        )
        self.client_obj = Client.objects.create(
            user=self.user, raison_sociale="Client Un"
        )

    def _point(self, **kwargs):
        defaults = {
            "client": self.client_obj,
            "nom": "Bar du coin",
            "adresse": "Lomé",
            "latitude": Decimal("6.131944"),
            "longitude": Decimal("1.222778"),
        }
        defaults.update(kwargs)
        return PointDepot(**defaults)

    def test_coordonnees_valides(self):
        self._point().full_clean()

    def test_latitude_hors_bornes(self):
        with self.assertRaises(ValidationError):
            self._point(latitude=Decimal("91")).full_clean()

    def test_longitude_hors_bornes(self):
        with self.assertRaises(ValidationError):
            self._point(longitude=Decimal("-181")).full_clean()

    def test_client_protege_contre_suppression(self):
        point = self._point()
        point.save()
        with self.assertRaises(ProtectedError):
            self.client_obj.delete()
