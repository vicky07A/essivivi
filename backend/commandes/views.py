from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ReadOnlyModelViewSet

from accounts.models import User
from accounts.permissions import IsAgent, IsClient, IsResponsable

from .exceptions import AccesRefuse, DemandeServiceError, TransitionInvalide
from .models import Demande
from .serializers import (
    AffecterSerializer,
    DemandeCreateSerializer,
    DemandeReadSerializer,
    MotifSerializer,
)
from .services import DemandeService


def _service_error(exc):
    if isinstance(exc, AccesRefuse):
        code = status.HTTP_403_FORBIDDEN
    elif isinstance(exc, TransitionInvalide):
        code = status.HTTP_409_CONFLICT
    else:
        code = status.HTTP_400_BAD_REQUEST
    return Response({"detail": str(exc) or "Requête invalide."}, status=code)


class DemandeViewSet(ReadOnlyModelViewSet):
    serializer_class = DemandeReadSerializer
    permission_classes = [IsAuthenticated]
    queryset = Demande.objects.all()

    def get_permissions(self):
        if self.action == "create":
            permission_classes = [IsClient]
        elif self.action in ("affecter", "cloturer_partiel"):
            permission_classes = [IsResponsable]
        elif self.action == "demarrer":
            permission_classes = [IsAgent]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        user = self.request.user
        queryset = Demande.objects.select_related(
            "point_depot__client"
        ).prefetch_related("lignes__boisson", "lignes__lignes_depot")

        if user.role == User.Role.CLIENT:
            queryset = queryset.filter(point_depot__client__user=user)
        elif user.role == User.Role.AGENT:
            queryset = queryset.filter(affectations__agent__user=user).distinct()

        statut = self.request.query_params.get("statut")
        if statut:
            queryset = queryset.filter(statut=statut)
        point_depot = self.request.query_params.get("point_depot")
        if point_depot:
            queryset = queryset.filter(point_depot_id=point_depot)
        return queryset

    @extend_schema(
        request=DemandeCreateSerializer,
        responses={201: DemandeReadSerializer},
    )
    def create(self, request, *args, **kwargs):
        serializer = DemandeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        lignes = [
            {"boisson": ligne["boisson"], "quantite": ligne["quantite"]}
            for ligne in data["lignes"]
        ]
        try:
            demande = DemandeService.soumettre(
                user=request.user,
                point_depot_id=data["point_depot"].pk,
                lignes=lignes,
                commentaire=data.get("commentaire", ""),
            )
        except DemandeServiceError as exc:
            return _service_error(exc)
        return Response(
            DemandeReadSerializer(demande).data,
            status=status.HTTP_201_CREATED,
        )

    @extend_schema(request=MotifSerializer, responses={200: DemandeReadSerializer})
    @action(detail=True, methods=["post"])
    def annuler(self, request, pk=None):
        demande = self.get_object()
        serializer = MotifSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            demande = DemandeService.annuler(
                demande_id=demande.pk,
                user=request.user,
                motif=serializer.validated_data.get("motif", ""),
            )
        except DemandeServiceError as exc:
            return _service_error(exc)
        return Response(DemandeReadSerializer(demande).data)

    @extend_schema(request=None, responses={200: DemandeReadSerializer})
    @action(detail=True, methods=["post"])
    def demarrer(self, request, pk=None):
        demande = self.get_object()
        try:
            demande = DemandeService.demarrer(
                demande_id=demande.pk,
                agent_user=request.user,
            )
        except DemandeServiceError as exc:
            return _service_error(exc)
        return Response(DemandeReadSerializer(demande).data)

    @extend_schema(request=AffecterSerializer, responses={200: DemandeReadSerializer})
    @action(detail=True, methods=["post"])
    def affecter(self, request, pk=None):
        demande = self.get_object()
        serializer = AffecterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            demande = DemandeService.affecter(
                demande_id=demande.pk,
                agent_id=serializer.validated_data["agent_id"],
                responsable=request.user,
                motif=serializer.validated_data.get("motif", ""),
            )
        except DemandeServiceError as exc:
            return _service_error(exc)
        return Response(DemandeReadSerializer(demande).data)

    @extend_schema(request=MotifSerializer, responses={200: DemandeReadSerializer})
    @action(detail=True, methods=["post"])
    def cloturer_partiel(self, request, pk=None):
        demande = self.get_object()
        serializer = MotifSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            demande = DemandeService.cloturer_partiel(
                demande_id=demande.pk,
                responsable=request.user,
                motif=serializer.validated_data.get("motif", ""),
            )
        except DemandeServiceError as exc:
            return _service_error(exc)
        return Response(DemandeReadSerializer(demande).data)

