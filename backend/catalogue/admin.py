from django.contrib import admin

from .models import Boisson, PointDepot


@admin.register(Boisson)
class BoissonAdmin(admin.ModelAdmin):
    list_display = ("code", "nom", "unite_vente", "prix_unitaire", "actif")
    list_filter = ("actif", "type")
    search_fields = ("code", "nom")


@admin.register(PointDepot)
class PointDepotAdmin(admin.ModelAdmin):
    list_display = ("nom", "client", "type", "actif")
    list_filter = ("actif", "type")
    search_fields = ("nom", "client__raison_sociale", "adresse")
