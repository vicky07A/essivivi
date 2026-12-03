from django.urls import path

from accounts import web_views as accounts_web
from catalogue import web_views as catalogue_web
from commandes import web_views as commandes_web
from tableau_de_bord import views as tableau_web

urlpatterns = [
    path("connexion/", accounts_web.web_login, name="web-login"),
    path("connexion/otp/", accounts_web.web_otp, name="web-otp"),
    path("deconnexion/", accounts_web.web_logout, name="web-logout"),
    path("", commandes_web.dashboard, name="web-dashboard"),
    path("rapport/", tableau_web.rapport, name="web-rapport"),
    path(
        "demandes/<int:pk>/",
        commandes_web.demande_detail,
        name="web-demande-detail",
    ),
    path(
        "demandes/<int:pk>/affecter/",
        commandes_web.demande_affecter,
        name="web-demande-affecter",
    ),
    path(
        "demandes/<int:pk>/annuler/",
        commandes_web.demande_annuler,
        name="web-demande-annuler",
    ),
    path(
        "demandes/<int:pk>/cloturer/",
        commandes_web.demande_cloturer,
        name="web-demande-cloturer",
    ),
    path("boissons/", catalogue_web.boisson_list, name="web-boisson-list"),
    path(
        "boissons/nouveau/",
        catalogue_web.boisson_create,
        name="web-boisson-create",
    ),
    path(
        "boissons/<int:pk>/modifier/",
        catalogue_web.boisson_edit,
        name="web-boisson-edit",
    ),
    path(
        "boissons/<int:pk>/basculer/",
        catalogue_web.boisson_toggle,
        name="web-boisson-toggle",
    ),
    path("points/", catalogue_web.point_list, name="web-point-list"),
    path("points/nouveau/", catalogue_web.point_create, name="web-point-create"),
    path(
        "points/<int:pk>/modifier/",
        catalogue_web.point_edit,
        name="web-point-edit",
    ),
    path(
        "points/<int:pk>/basculer/",
        catalogue_web.point_toggle,
        name="web-point-toggle",
    ),
    path("comptes/", accounts_web.compte_list, name="web-compte-list"),
    path("comptes/nouveau/", accounts_web.compte_create, name="web-compte-create"),
    path(
        "comptes/<int:pk>/basculer/",
        accounts_web.compte_toggle,
        name="web-compte-toggle",
    ),
]
