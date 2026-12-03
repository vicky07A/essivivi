from audit import services as audit_services
from audit.models import JournalAudit
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import get_object_or_404, redirect, render
from django_otp.plugins.otp_totp.models import TOTPDevice

from . import services
from .decorators import responsable_required
from .forms import CompteForm, WebLoginForm, WebOTPForm
from .models import User
from .provisioning import create_account


def web_login(request):
    if request.user.is_authenticated and request.user.role == User.Role.RESPONSABLE:
        return redirect("web-dashboard")

    form = WebLoginForm(request.POST or None)
    error = None

    if request.method == "POST" and form.is_valid():
        username = form.cleaned_data["username"]
        password = form.cleaned_data["password"]
        if services.is_throttled("login", username):
            error = "Trop de tentatives. Réessayez plus tard."
        else:
            user = authenticate(request, username=username, password=password)
            if user is None:
                services.register_failure("login", username)
                error = "Identifiants invalides."
                audit_services.enregistrer(
                    action=JournalAudit.Action.ECHEC_CONNEXION,
                    metadonnees={"username": username, "motif": "identifiants"},
                    request=request,
                )
            elif not user.is_active:
                error = "Ce compte est désactivé."
                audit_services.enregistrer(
                    action=JournalAudit.Action.ECHEC_CONNEXION,
                    metadonnees={"username": username, "motif": "compte_desactive"},
                    request=request,
                )
            elif user.role != User.Role.RESPONSABLE:
                error = "Cet espace est réservé au responsable."
                audit_services.enregistrer(
                    action=JournalAudit.Action.ECHEC_CONNEXION,
                    auteur=user,
                    metadonnees={"username": username, "motif": "role"},
                    request=request,
                )
            elif not TOTPDevice.objects.filter(user=user, confirmed=True).exists():
                error = "Un enrôlement 2FA est requis pour ce compte."
                audit_services.enregistrer(
                    action=JournalAudit.Action.ECHEC_CONNEXION,
                    auteur=user,
                    metadonnees={"username": username, "motif": "2fa_absent"},
                    request=request,
                )
            else:
                services.clear_failures("login", username)
                request.session["2fa_user_id"] = user.pk
                request.session["2fa_next"] = request.GET.get("next", "")
                return redirect("web-otp")

    return render(
        request,
        "responsable/login.html",
        {"form": form, "error": error, "next": request.GET.get("next", "")},
    )


def web_otp(request):
    user_id = request.session.get("2fa_user_id")
    if not user_id:
        return redirect("web-login")

    user = User.objects.filter(pk=user_id, is_active=True).first()
    if user is None:
        request.session.pop("2fa_user_id", None)
        return redirect("web-login")

    form = WebOTPForm(request.POST or None)
    error = None

    if request.method == "POST" and form.is_valid():
        identifier = str(user.pk)
        if services.is_throttled("otp", identifier):
            error = "Trop de tentatives. Réessayez plus tard."
        elif services.verify_user_otp(user, form.cleaned_data["otp"]):
            services.clear_failures("otp", identifier)
            next_url = request.session.pop("2fa_next", "")
            request.session.pop("2fa_user_id", None)
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            audit_services.enregistrer(
                action=JournalAudit.Action.CONNEXION,
                auteur=user,
                metadonnees={"canal": "web"},
                request=request,
            )
            return redirect(next_url or "web-dashboard")
        else:
            services.register_failure("otp", identifier)
            error = "Code de vérification invalide."

    return render(request, "responsable/otp.html", {"form": form, "error": error})


def web_logout(request):
    if request.user.is_authenticated:
        audit_services.enregistrer(
            action=JournalAudit.Action.DECONNEXION,
            auteur=request.user,
            metadonnees={"canal": "web"},
            request=request,
        )
    logout(request)
    return redirect("web-login")


@responsable_required
def compte_list(request):
    comptes = User.objects.select_related(
        "client_profile", "agent_profile"
    ).order_by("username")
    return render(request, "responsable/compte_list.html", {"comptes": comptes})


@responsable_required
def compte_create(request):
    form = CompteForm(request.POST or None)
    created = None

    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        user, device, codes = create_account(
            username=data["username"],
            password=data["password"],
            role=data["role"],
            email=data["email"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            matricule=data["matricule"],
            raison_sociale=data["raison_sociale"],
            telephone=data["telephone"],
            adresse=data["adresse"],
        )
        created = {
            "user": user,
            "config_url": device.config_url,
            "codes": codes,
        }
        audit_services.enregistrer(
            action=JournalAudit.Action.CREATION_COMPTE,
            auteur=request.user,
            objet=user,
            metadonnees={"role": user.role, "username": user.username},
            request=request,
        )
        messages.success(request, f"Compte « {user.username} » créé.")
        form = CompteForm()

    return render(
        request,
        "responsable/compte_form.html",
        {"form": form, "created": created},
    )


@responsable_required
def compte_toggle(request, pk):
    if request.method != "POST":
        return redirect("web-compte-list")

    user = get_object_or_404(User, pk=pk)
    if user == request.user:
        messages.error(request, "Vous ne pouvez pas désactiver votre propre compte.")
        return redirect("web-compte-list")

    user.is_active = not user.is_active
    user.save(update_fields=["is_active"])
    action = (
        JournalAudit.Action.ACTIVATION_COMPTE
        if user.is_active
        else JournalAudit.Action.DESACTIVATION_COMPTE
    )
    audit_services.enregistrer(
        action=action,
        auteur=request.user,
        objet=user,
        metadonnees={"username": user.username},
        request=request,
    )
    etat = "activé" if user.is_active else "désactivé"
    messages.success(request, f"Le compte « {user.username} » a été {etat}.")
    return redirect("web-compte-list")
