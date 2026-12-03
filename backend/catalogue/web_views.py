from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import responsable_required

from .forms import BoissonForm, PointDepotForm
from .models import Boisson, PointDepot


@responsable_required
def boisson_list(request):
    boissons = Boisson.objects.all()
    return render(request, "responsable/boisson_list.html", {"boissons": boissons})


def _save_boisson(request, instance=None):
    form = BoissonForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        boisson = form.save()
        messages.success(request, f"Boisson « {boisson.nom} » enregistrée.")
        return redirect("web-boisson-list")
    return render(request, "responsable/boisson_form.html", {"form": form})


@responsable_required
def boisson_create(request):
    return _save_boisson(request)


@responsable_required
def boisson_edit(request, pk):
    boisson = get_object_or_404(Boisson, pk=pk)
    return _save_boisson(request, instance=boisson)


@responsable_required
def boisson_toggle(request, pk):
    if request.method != "POST":
        return redirect("web-boisson-list")
    boisson = get_object_or_404(Boisson, pk=pk)
    boisson.actif = not boisson.actif
    boisson.save(update_fields=["actif"])
    etat = "activée" if boisson.actif else "désactivée"
    messages.success(request, f"Boisson « {boisson.nom} » {etat}.")
    return redirect("web-boisson-list")


@responsable_required
def point_list(request):
    points = PointDepot.objects.select_related("client")
    return render(request, "responsable/point_list.html", {"points": points})


def _save_point(request, instance=None):
    form = PointDepotForm(request.POST or None, instance=instance)
    if request.method == "POST" and form.is_valid():
        point = form.save()
        messages.success(request, f"Point « {point.nom} » enregistré.")
        return redirect("web-point-list")
    return render(request, "responsable/point_form.html", {"form": form})


@responsable_required
def point_create(request):
    return _save_point(request)


@responsable_required
def point_edit(request, pk):
    point = get_object_or_404(PointDepot, pk=pk)
    return _save_point(request, instance=point)


@responsable_required
def point_toggle(request, pk):
    if request.method != "POST":
        return redirect("web-point-list")
    point = get_object_or_404(PointDepot, pk=pk)
    point.actif = not point.actif
    point.save(update_fields=["actif"])
    etat = "activé" if point.actif else "désactivé"
    messages.success(request, f"Point « {point.nom} » {etat}.")
    return redirect("web-point-list")
