from rest_framework import filters
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ReadOnlyModelViewSet

from accounts.models import User

from .models import Boisson, PointDepot
from .serializers import BoissonSerializer, PointDepotSerializer


class BoissonViewSet(ReadOnlyModelViewSet):
    serializer_class = BoissonSerializer
    permission_classes = [IsAuthenticated]
    queryset = Boisson.objects.filter(actif=True)
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["code", "nom"]
    ordering_fields = ["nom", "prix_unitaire"]


class PointDepotViewSet(ReadOnlyModelViewSet):
    serializer_class = PointDepotSerializer
    permission_classes = [IsAuthenticated]
    queryset = PointDepot.objects.all()
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["nom", "adresse"]
    ordering_fields = ["nom"]

    def get_queryset(self):
        queryset = PointDepot.objects.filter(actif=True).select_related("client")
        if self.request.user.role == User.Role.CLIENT:
            queryset = queryset.filter(client__user=self.request.user)
        return queryset
