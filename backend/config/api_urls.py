from django.urls import path
from rest_framework.routers import DefaultRouter

from catalogue.views import BoissonViewSet, PointDepotViewSet
from commandes.views import DemandeViewSet
from livraisons.views import DepotViewSet
from tableau_de_bord.views import RapportView

router = DefaultRouter()
router.register("boissons", BoissonViewSet, basename="boisson")
router.register("points-depot", PointDepotViewSet, basename="pointdepot")
router.register("demandes", DemandeViewSet, basename="demande")
router.register("depots", DepotViewSet, basename="depot")

urlpatterns = router.urls + [
    path("rapports/", RapportView.as_view(), name="rapport"),
]
