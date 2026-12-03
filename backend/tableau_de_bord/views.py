from accounts.decorators import responsable_required
from accounts.models import Agent
from accounts.permissions import IsResponsable
from catalogue.models import PointDepot
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from django.shortcuts import render
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import RapportService

_FILTRES = [
    OpenApiParameter(
        "date_debut",
        OpenApiTypes.DATE,
        description="Date de début (incluse), au format AAAA-MM-JJ.",
    ),
    OpenApiParameter(
        "date_fin",
        OpenApiTypes.DATE,
        description="Date de fin (incluse), au format AAAA-MM-JJ.",
    ),
    OpenApiParameter("agent", OpenApiTypes.INT, description="Identifiant de l'agent."),
    OpenApiParameter(
        "point",
        OpenApiTypes.INT,
        description="Identifiant du point de dépôt.",
    ),
]


def _filtres_depuis_requete(params):
    return {
        "date_debut": params.get("date_debut", ""),
        "date_fin": params.get("date_fin", ""),
        "agent_id": params.get("agent", ""),
        "point_depot_id": params.get("point", ""),
    }


@responsable_required
def rapport(request):
    filtres = _filtres_depuis_requete(request.GET)
    donnees = RapportService.generer(**filtres)
    agents = (
        Agent.objects.filter(user__is_active=True)
        .select_related("user")
        .order_by("matricule")
    )
    points = PointDepot.objects.select_related("client").order_by("nom")
    return render(
        request,
        "responsable/rapport.html",
        {
            "rapport": donnees,
            "agents": agents,
            "points": points,
            "filtres": filtres,
        },
    )


class RapportView(APIView):
    permission_classes = [IsResponsable]

    @extend_schema(
        parameters=_FILTRES,
        responses={200: OpenApiTypes.OBJECT},
        description="Agrégats des ventes et encaissements pour le responsable.",
    )
    def get(self, request):
        donnees = RapportService.generer(
            **_filtres_depuis_requete(request.query_params)
        )
        return Response(donnees)
