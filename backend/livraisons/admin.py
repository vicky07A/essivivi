from django.contrib import admin

from .models import CleIdempotence, Depot, LigneDepot, Paiement


class LigneDepotInline(admin.TabularInline):
    model = LigneDepot
    extra = 0
    autocomplete_fields = ["boisson", "ligne_demande"]


class PaiementInline(admin.TabularInline):
    model = Paiement
    extra = 0


@admin.register(Depot)
class DepotAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "point_depot",
        "agent",
        "affectation",
        "date_depot",
    )
    list_filter = ("date_depot",)
    search_fields = ("point_depot__nom", "agent__matricule")
    autocomplete_fields = ["point_depot", "agent", "affectation"]
    inlines = [LigneDepotInline, PaiementInline]


@admin.register(LigneDepot)
class LigneDepotAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "depot",
        "boisson",
        "quantite",
        "prix_unitaire",
    )
    autocomplete_fields = ["depot", "boisson", "ligne_demande"]


@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "depot",
        "agent",
        "montant",
        "mode",
        "date_encaissement",
    )
    list_filter = ("mode", "date_encaissement")
    search_fields = ("reference", "agent__matricule")
    autocomplete_fields = ["depot", "agent"]


@admin.register(CleIdempotence)
class CleIdempotenceAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "utilisateur",
        "action",
        "cle",
        "code_http",
        "date_creation",
    )
    list_filter = ("action", "code_http")
    search_fields = ("cle", "utilisateur__username")
    readonly_fields = (
        "utilisateur",
        "action",
        "cle",
        "empreinte",
        "code_http",
        "reponse",
        "date_creation",
    )
