from rest_framework.routers import DefaultRouter

from catalogue.views import BoissonViewSet, PointDepotViewSet
from commandes.views import DemandeViewSet

router = DefaultRouter()
router.register("boissons", BoissonViewSet, basename="boisson")
router.register("points-depot", PointDepotViewSet, basename="pointdepot")
router.register("demandes", DemandeViewSet, basename="demande")

urlpatterns = router.urls
