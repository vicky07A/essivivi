from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import responsable_required
from accounts.models import Agent
from catalogue.models import PointDepot
from livraisons.models import Depot

from .exceptions import DemandeServiceError
from .models import Demande
from .services import DemandeService


@responsable_required
def dashboard(request):
    demandes = Demande.objects.select_related("point_depot__client").prefetch_related(
        "lignes", "affectations__agent"
    )

    statut = request.GET.get("statut", "")
    if statut in Demande.Statut.values:
        demandes = demandes.filter(statut=statut)

    point_depot = request.GET.get("point_depot", "")
    if point_depot.isdigit():
        demandes = demandes.filter(point_depot_id=point_depot)

    return render(
        request,
        "responsable/dashboard.html",
        {
            "demandes": demandes,
            "statuts": Demande.Statut.choices,
            "points": PointDepot.objects.select_related("client").order_by("nom"),
            "filtre_statut": statut,
            "filtre_point": point_depot,
        },
    )


@responsable_required
def demande_detail(request, pk):
    demande = get_object_or_404(
        Demande.objects.select_related("point_depot__client").prefetch_related(
            "lignes__boisson",
            "lignes__lignes_depot",
            "affectations__agent__user",
            "evenements__utilisateur",
        ),
        pk=pk,
    )
    agents = Agent.objects.filter(user__is_active=True).select_related("user")
    depots = (
        Depot.objects.filter(affectation__demande=demande)
        .select_related("point_depot", "agent__user")
        .prefetch_related("lignes__boisson", "paiements")
        .order_by("date_depot", "id")
    )
    return render(
        request,
        "responsable/demande_detail.html",
        {"demande": demande, "agents": agents, "depots": depots},
    )


@responsable_required
def demande_affecter(request, pk):
    if request.method != "POST":
        return redirect("web-demande-detail", pk=pk)

    agent_id = request.POST.get("agent_id", "")
    motif = request.POST.get("motif", "")
    if not agent_id.isdigit():
        messages.error(request, "Sélectionnez un agent.")
        return redirect("web-demande-detail", pk=pk)

    try:
        DemandeService.affecter(
            demande_id=pk,
            agent_id=int(agent_id),
            responsable=request.user,
            motif=motif,
        )
        messages.success(request, "Demande affectée.")
    except DemandeServiceError as exc:
        messages.error(request, str(exc))
    return redirect("web-demande-detail", pk=pk)


@responsable_required
def demande_annuler(request, pk):
    if request.method != "POST":
        return redirect("web-demande-detail", pk=pk)

    motif = request.POST.get("motif", "")
    try:
        DemandeService.annuler(
            demande_id=pk,
            user=request.user,
            motif=motif,
        )
        messages.success(request, "Demande annulée.")
    except DemandeServiceError as exc:
        messages.error(request, str(exc))
    return redirect("web-demande-detail", pk=pk)


@responsable_required
def demande_cloturer(request, pk):
    if request.method != "POST":
        return redirect("web-demande-detail", pk=pk)

    motif = request.POST.get("motif", "")
    try:
        DemandeService.cloturer_partiel(
            demande_id=pk,
            responsable=request.user,
            motif=motif,
        )
        messages.success(request, "Solde de la demande clôturé.")
    except DemandeServiceError as exc:
        messages.error(request, str(exc))
    return redirect("web-demande-detail", pk=pk)
