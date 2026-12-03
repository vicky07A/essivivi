from rest_framework import serializers

from catalogue.models import Boisson, PointDepot
from catalogue.serializers import BoissonSerializer, PointDepotSerializer

from .models import Demande, LigneDemande


class LigneDemandeCreateSerializer(serializers.Serializer):
    boisson_id = serializers.PrimaryKeyRelatedField(
        queryset=Boisson.objects.filter(actif=True),
        source="boisson",
    )
    quantite = serializers.IntegerField(min_value=1)


class DemandeCreateSerializer(serializers.Serializer):
    point_depot_id = serializers.PrimaryKeyRelatedField(
        queryset=PointDepot.objects.filter(actif=True),
        source="point_depot",
    )
    lignes = LigneDemandeCreateSerializer(many=True, allow_empty=False)
    commentaire = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_lignes(self, value):
        boisson_ids = [ligne["boisson"].pk for ligne in value]
        if len(boisson_ids) != len(set(boisson_ids)):
            raise serializers.ValidationError(
                "Une boisson ne peut apparaître qu'une fois par demande."
            )
        return value


class LigneDemandeReadSerializer(serializers.ModelSerializer):
    boisson = BoissonSerializer(read_only=True)
    montant = serializers.SerializerMethodField()
    quantite_livree = serializers.SerializerMethodField()
    quantite_restante = serializers.SerializerMethodField()

    class Meta:
        model = LigneDemande
        fields = [
            "id",
            "boisson",
            "quantite",
            "prix_unitaire",
            "montant",
            "quantite_livree",
            "quantite_restante",
        ]

    def get_montant(self, obj) -> int:
        return obj.quantite * obj.prix_unitaire

    def get_quantite_livree(self, obj) -> int:
        return obj.quantite_livree

    def get_quantite_restante(self, obj) -> int:
        return obj.quantite_restante


class DemandeReadSerializer(serializers.ModelSerializer):
    point_depot = PointDepotSerializer(read_only=True)
    lignes = LigneDemandeReadSerializer(many=True, read_only=True)
    affectation_active = serializers.SerializerMethodField()

    class Meta:
        model = Demande
        fields = [
            "id",
            "reference",
            "point_depot",
            "statut",
            "date_soumission",
            "commentaire",
            "lignes",
            "affectation_active",
        ]

    def get_affectation_active(self, obj) -> dict | None:
        affectation = (
            obj.affectations.filter(date_fin__isnull=True)
            .select_related("agent__user")
            .first()
        )
        if affectation is None:
            return None
        return {
            "id": affectation.id,
            "agent_id": affectation.agent_id,
            "matricule": affectation.agent.matricule,
            "date_debut": affectation.date_debut,
        }


class MotifSerializer(serializers.Serializer):
    motif = serializers.CharField(required=False, allow_blank=True, default="")


class AffecterSerializer(serializers.Serializer):
    agent_id = serializers.IntegerField()
    motif = serializers.CharField(required=False, allow_blank=True, default="")
