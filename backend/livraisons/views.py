import json

from django.utils.dateparse import parse_datetime
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.viewsets import ReadOnlyModelViewSet

from accounts.models import User
from accounts.permissions import IsAgent

from .exceptions import (
    AccesRefuse,
    IdempotenceConflit,
    LivraisonServiceError,
    MontantDepasse,
    QuantiteDepassee,
    StatutInvalide,
)
from .idempotence import IdempotenceService
from .models import Depot
from .serializers import (
    DepotCreateSerializer,
    DepotReadSerializer,
    PaiementCreateSerializer,
    PaiementReadSerializer,
)
from .services import DepotService, PaiementService


def _service_error(exc: LivraisonServiceError):
    if isinstance(exc, AccesRefuse):
        code = status.HTTP_403_FORBIDDEN
    elif isinstance(
        exc,
        (StatutInvalide, IdempotenceConflit, QuantiteDepassee, MontantDepasse),
    ):
        code = status.HTTP_409_CONFLICT
    else:
        code = status.HTTP_400_BAD_REQUEST
    return Response(
        {"detail": str(exc) or "Requête invalide."},
        status=code,
    )


def _json_safe(data):
    return json.loads(JSONRenderer().render(data))


def _iso(value):
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    parsed = parse_datetime(str(value))
    return parsed.isoformat() if parsed else str(value)


def _cle_idempotence(request, data):
    return (
        request.headers.get("Idempotency-Key")
        or data.get("cle_idempotence")
        or ""
    ).strip()


def _payload_depot(data):
    lignes = [
        {
            "ligne_demande_id": ligne.get("ligne_demande_id"),
            "boisson_id": ligne.get("boisson_id"),
            "quantite": ligne["quantite"],
        }
        for ligne in data["lignes"]
    ]
    lignes.sort(
        key=lambda ligne: (
            ligne["ligne_demande_id"] or 0,
            ligne["boisson_id"] or 0,
        )
    )
    return {
        "affectation_id": data.get("affectation_id"),
        "point_depot_id": data.get("point_depot_id"),
        "date_depot": _iso(data.get("date_depot")),
        "lignes": lignes,
    }


def _payload_paiement(depot, data):
    return {
        "depot_id": depot.pk,
        "montant": data["montant"],
        "mode": data["mode"],
        "reference": data.get("reference", ""),
        "date_encaissement": _iso(data.get("date_encaissement")),
    }


class DepotViewSet(ReadOnlyModelViewSet):
    serializer_class = DepotReadSerializer
    permission_classes = [IsAuthenticated]
    queryset = Depot.objects.all()

    def get_permissions(self):
        if self.action in ("create", "paiements"):
            permission_classes = [IsAgent]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def get_serializer_class(self):
        if self.action == "create":
            return DepotCreateSerializer
        if self.action == "paiements":
            return PaiementCreateSerializer
        return DepotReadSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = Depot.objects.select_related(
            "point_depot__client",
            "agent__user",
            "affectation__demande",
        ).prefetch_related("lignes__boisson", "paiements")

        if user.role == User.Role.CLIENT:
            queryset = queryset.filter(point_depot__client__user=user)
        elif user.role == User.Role.AGENT:
            queryset = queryset.filter(agent__user=user)

        demande = self.request.query_params.get("demande")
        if demande:
            queryset = queryset.filter(affectation__demande_id=demande)
        affectation = self.request.query_params.get("affectation")
        if affectation:
            queryset = queryset.filter(affectation_id=affectation)
        point_depot = self.request.query_params.get("point_depot")
        if point_depot:
            queryset = queryset.filter(point_depot_id=point_depot)
        agent = self.request.query_params.get("agent")
        if agent:
            queryset = queryset.filter(agent_id=agent)
        return queryset

    @extend_schema(
        request=DepotCreateSerializer,
        responses={201: DepotReadSerializer},
    )
    def create(self, request, *args, **kwargs):
        serializer = DepotCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        cle = _cle_idempotence(request, data)

        def enregistrer():
            depot = DepotService.enregistrer(
                agent_user=request.user,
                affectation_id=data.get("affectation_id"),
                point_depot_id=data.get("point_depot_id"),
                lignes=data["lignes"],
                date_depot=data.get("date_depot"),
            )
            return (
                _json_safe(DepotReadSerializer(depot).data),
                status.HTTP_201_CREATED,
            )

        try:
            reponse, code, rejoue = IdempotenceService.executer(
                utilisateur=request.user,
                action="depot.create",
                cle=cle,
                payload=_payload_depot(data),
                fonction=enregistrer,
            )
        except LivraisonServiceError as exc:
            return _service_error(exc)

        headers = {"Idempotent-Replayed": "true"} if rejoue else None
        return Response(reponse, status=code, headers=headers)

    @extend_schema(
        request=PaiementCreateSerializer,
        responses={201: PaiementReadSerializer},
    )
    @action(detail=True, methods=["post"])
    def paiements(self, request, pk=None):
        depot = self.get_object()
        serializer = PaiementCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        cle = _cle_idempotence(request, data)

        def encaisser():
            paiement = PaiementService.encaisser(
                agent_user=request.user,
                depot_id=depot.pk,
                montant=data["montant"],
                mode=data["mode"],
                reference=data.get("reference", ""),
                date_encaissement=data.get("date_encaissement"),
            )
            return (
                _json_safe(PaiementReadSerializer(paiement).data),
                status.HTTP_201_CREATED,
            )

        try:
            reponse, code, rejoue = IdempotenceService.executer(
                utilisateur=request.user,
                action="paiement.create",
                cle=cle,
                payload=_payload_paiement(depot, data),
                fonction=encaisser,
            )
        except LivraisonServiceError as exc:
            return _service_error(exc)

        headers = {"Idempotent-Replayed": "true"} if rejoue else None
        return Response(reponse, status=code, headers=headers)
