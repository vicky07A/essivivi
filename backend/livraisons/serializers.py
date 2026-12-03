from rest_framework import serializers

from catalogue.serializers import BoissonSerializer, PointDepotSerializer

from .models import Depot, LigneDepot, Paiement


class LigneDepotCreateSerializer(serializers.Serializer):
    ligne_demande_id = serializers.IntegerField(required=False)
    boisson_id = serializers.IntegerField(required=False)
    quantite = serializers.IntegerField(min_value=1)


class DepotCreateSerializer(serializers.Serializer):
    affectation_id = serializers.IntegerField(required=False)
    point_depot_id = serializers.IntegerField(required=False)
    date_depot = serializers.DateTimeField(required=False, allow_null=True)
    lignes = LigneDepotCreateSerializer(many=True, allow_empty=False)
    cle_idempotence = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=128,
    )

    def validate(self, attrs):
        affectation_id = attrs.get("affectation_id")
        point_depot_id = attrs.get("point_depot_id")
        if (affectation_id is None) == (point_depot_id is None):
            raise serializers.ValidationError(
                "Indiquez soit une affectation, soit un point de dépôt direct."
            )

        for ligne in attrs["lignes"]:
            ligne_demande_id = ligne.get("ligne_demande_id")
            boisson_id = ligne.get("boisson_id")
            if (ligne_demande_id is None) == (boisson_id is None):
                raise serializers.ValidationError(
                    "Chaque ligne doit viser soit une ligne de demande, "
                    "soit une boisson."
                )
            if affectation_id is not None and ligne_demande_id is None:
                raise serializers.ValidationError(
                    "Un dépôt lié à une affectation utilise des lignes de demande."
                )
            if point_depot_id is not None and boisson_id is None:
                raise serializers.ValidationError(
                    "Un dépôt direct utilise des boissons du catalogue."
                )
        return attrs


class LigneDepotReadSerializer(serializers.ModelSerializer):
    boisson = BoissonSerializer(read_only=True)
    ligne_demande = serializers.IntegerField(
        source="ligne_demande_id",
        read_only=True,
        allow_null=True,
    )
    montant = serializers.SerializerMethodField()

    class Meta:
        model = LigneDepot
        fields = [
            "id",
            "boisson",
            "ligne_demande",
            "quantite",
            "prix_unitaire",
            "montant",
        ]

    def get_montant(self, obj) -> int:
        return obj.quantite * obj.prix_unitaire


class PaiementCreateSerializer(serializers.Serializer):
    montant = serializers.IntegerField(min_value=1)
    mode = serializers.ChoiceField(
        choices=Paiement.Mode.choices,
        default=Paiement.Mode.ESPECES,
    )
    reference = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=100,
        default="",
    )
    date_encaissement = serializers.DateTimeField(
        required=False,
        allow_null=True,
    )
    cle_idempotence = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=128,
    )


class PaiementReadSerializer(serializers.ModelSerializer):
    agent_id = serializers.IntegerField(read_only=True)
    agent_matricule = serializers.CharField(
        source="agent.matricule",
        read_only=True,
    )
    mode_label = serializers.CharField(
        source="get_mode_display",
        read_only=True,
    )

    class Meta:
        model = Paiement
        fields = [
            "id",
            "depot",
            "agent_id",
            "agent_matricule",
            "montant",
            "mode",
            "mode_label",
            "reference",
            "date_encaissement",
            "date_saisie",
        ]


class DepotReadSerializer(serializers.ModelSerializer):
    point_depot = PointDepotSerializer(read_only=True)
    agent_id = serializers.IntegerField(read_only=True)
    agent_matricule = serializers.CharField(
        source="agent.matricule",
        read_only=True,
    )
    affectation = serializers.IntegerField(
        source="affectation_id",
        read_only=True,
        allow_null=True,
    )
    demande = serializers.SerializerMethodField()
    demande_reference = serializers.SerializerMethodField()
    lignes = LigneDepotReadSerializer(many=True, read_only=True)
    paiements = PaiementReadSerializer(many=True, read_only=True)
    montant = serializers.SerializerMethodField()
    montant_paye = serializers.SerializerMethodField()
    reste_a_payer = serializers.SerializerMethodField()

    class Meta:
        model = Depot
        fields = [
            "id",
            "point_depot",
            "agent_id",
            "agent_matricule",
            "affectation",
            "demande",
            "demande_reference",
            "date_depot",
            "date_saisie",
            "lignes",
            "montant",
            "montant_paye",
            "reste_a_payer",
            "paiements",
        ]

    def get_demande(self, obj) -> int | None:
        return obj.affectation.demande_id if obj.affectation_id else None

    def get_demande_reference(self, obj) -> str | None:
        return obj.affectation.demande.reference if obj.affectation_id else None

    def get_montant(self, obj) -> int:
        return obj.montant

    def get_montant_paye(self, obj) -> int:
        return obj.montant_paye

    def get_reste_a_payer(self, obj) -> int:
        return obj.reste_a_payer
