from rest_framework import serializers

from .models import Boisson, PointDepot


class BoissonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Boisson
        fields = [
            "id",
            "code",
            "nom",
            "type",
            "unite_vente",
            "prix_unitaire",
            "actif",
        ]
        read_only_fields = ["id"]


class PointDepotSerializer(serializers.ModelSerializer):
    class Meta:
        model = PointDepot
        fields = [
            "id",
            "client",
            "nom",
            "type",
            "adresse",
            "latitude",
            "longitude",
            "actif",
        ]
        read_only_fields = ["id"]
