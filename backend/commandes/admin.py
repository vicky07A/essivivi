from django.contrib import admin

from .models import Affectation, Demande, EvenementDemande, LigneDemande


class LigneDemandeInline(admin.TabularInline):
    model = LigneDemande
    extra = 0


@admin.register(Demande)
class DemandeAdmin(admin.ModelAdmin):
    list_display = ("reference", "point_depot", "statut", "date_soumission")
    list_filter = ("statut", "date_soumission")
    search_fields = ("reference", "point_depot__nom", "point_depot__client__raison_sociale")
    readonly_fields = ("reference", "date_soumission")
    inlines = [LigneDemandeInline]


@admin.register(LigneDemande)
class LigneDemandeAdmin(admin.ModelAdmin):
    list_display = ("id", "demande", "boisson", "quantite", "prix_unitaire")
    search_fields = ("demande__reference", "boisson__nom", "boisson__code")
    autocomplete_fields = ["demande", "boisson"]


@admin.register(Affectation)
class AffectationAdmin(admin.ModelAdmin):
    list_display = ("demande", "agent", "responsable", "date_debut", "date_fin")
    list_filter = ("date_debut", "date_fin")
    search_fields = ("demande__reference", "agent__matricule")


@admin.register(EvenementDemande)
class EvenementDemandeAdmin(admin.ModelAdmin):
    list_display = ("demande", "etat_precedent", "nouvel_etat", "utilisateur", "date")
    list_filter = ("nouvel_etat", "date")
    search_fields = ("demande__reference", "utilisateur__username")
    readonly_fields = ("date",)
