from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Agent, Client, User
from accounts.provisioning import create_account
from catalogue.models import Boisson, PointDepot
from commandes.models import Demande
from commandes.services import DemandeService
from livraisons.models import Paiement
from livraisons.services import DepotService, PaiementService

MOT_DE_PASSE = "Demo!2026"


class Command(BaseCommand):
    help = "Crée un jeu de données de démonstration pour ESSIVIVI."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default=MOT_DE_PASSE,
            help="Mot de passe commun aux comptes de démonstration.",
        )

    def _compte(self, *, username, password, role, **extra):
        user = User.objects.filter(username=username).first()
        if user is not None:
            if role == User.Role.CLIENT:
                Client.objects.get_or_create(
                    user=user,
                    defaults={
                        "raison_sociale": extra.get("raison_sociale", username),
                        "telephone": extra.get("telephone", ""),
                        "adresse": extra.get("adresse", ""),
                    },
                )
            elif role == User.Role.AGENT:
                Agent.objects.get_or_create(
                    user=user,
                    defaults={"matricule": extra.get("matricule", username)},
                )
            return user, None, []

        return create_account(
            username=username,
            password=password,
            role=role,
            email=extra.get("email", ""),
            first_name=extra.get("first_name", ""),
            last_name=extra.get("last_name", ""),
            matricule=extra.get("matricule", ""),
            raison_sociale=extra.get("raison_sociale", ""),
            telephone=extra.get("telephone", ""),
            adresse=extra.get("adresse", ""),
        )

    def _boisson(self, code, nom, type_boisson, unite, prix):
        boisson, _ = Boisson.objects.get_or_create(
            code=code,
            defaults={
                "nom": nom,
                "type": type_boisson,
                "unite_vente": unite,
                "prix_unitaire": prix,
            },
        )
        return boisson

    def _point(self, client, nom, type_point, adresse, latitude, longitude):
        point, _ = PointDepot.objects.get_or_create(
            client=client,
            nom=nom,
            defaults={
                "type": type_point,
                "adresse": adresse,
                "latitude": Decimal(latitude),
                "longitude": Decimal(longitude),
            },
        )
        return point

    def handle(self, *args, **options):
        password = options["password"]
        nouveaux_comptes = []

        with transaction.atomic():
            responsable, device, codes = self._compte(
                username="demo_responsable",
                password=password,
                role=User.Role.RESPONSABLE,
                first_name="Awa",
                last_name="Responsable",
                email="responsable@essivivi.demo",
            )
            if device is not None:
                nouveaux_comptes.append((responsable, device, codes))
            client_user, device, codes = self._compte(
                username="demo_client",
                password=password,
                role=User.Role.CLIENT,
                first_name="Kodjo",
                last_name="Client",
                raison_sociale="Démo SARL",
                telephone="90000001",
                adresse="Lomé",
            )
            if device is not None:
                nouveaux_comptes.append((client_user, device, codes))
            agent1_user, device, codes = self._compte(
                username="demo_agent1",
                password=password,
                role=User.Role.AGENT,
                first_name="Afi",
                last_name="Agent",
                matricule="AG-DEMO-1",
            )
            if device is not None:
                nouveaux_comptes.append((agent1_user, device, codes))
            agent2_user, device, codes = self._compte(
                username="demo_agent2",
                password=password,
                role=User.Role.AGENT,
                first_name="Kossi",
                last_name="Agent",
                matricule="AG-DEMO-2",
            )
            if device is not None:
                nouveaux_comptes.append((agent2_user, device, codes))

            client_profile = Client.objects.get(user=client_user)
            agent1 = Agent.objects.get(user=agent1_user)
            agent2 = Agent.objects.get(user=agent2_user)

            biere_blonde = self._boisson(
                "DEMO-BIERE-BLONDE", "Bière blonde", "biere", "casier", 3000
            )
            biere_brune = self._boisson(
                "DEMO-BIERE-BRUNE", "Bière brune", "biere", "casier", 3500
            )
            soda = self._boisson("DEMO-SODA", "Soda cola", "sucrerie", "casier", 2500)
            eau = self._boisson(
                "DEMO-EAU", "Eau minérale", "eau", "pack", 1000
            )
            jus = self._boisson(
                "DEMO-JUS", "Jus d'orange", "jus", "carton", 1500
            )

            point_palmier = self._point(
                client_profile,
                "Bar Le Palmier",
                "BAR",
                "Bè-Kpota, Lomé",
                "6.131944",
                "1.222778",
            )
            point_awa = self._point(
                client_profile,
                "Restaurant Chez Awa",
                "RESTAURANT",
                "Adidogomé, Lomé",
                "6.172500",
                "1.166700",
            )
            point_campus = self._point(
                client_profile,
                "Cafétéria Campus",
                "CAFETERIA",
                "Université de Lomé",
                "6.175000",
                "1.215000",
            )

            if not Demande.objects.filter(
                point_depot__client=client_profile
            ).exists():
                DemandeService.soumettre(
                    user=client_user,
                    point_depot_id=point_palmier.pk,
                    lignes=[
                        {"boisson": biere_blonde, "quantite": 5},
                        {"boisson": soda, "quantite": 2},
                    ],
                    commentaire="Commande de démonstration à affecter.",
                )

                demande_affectee = DemandeService.soumettre(
                    user=client_user,
                    point_depot_id=point_awa.pk,
                    lignes=[{"boisson": biere_brune, "quantite": 10}],
                    commentaire="Commande de démonstration déjà affectée.",
                )
                DemandeService.affecter(
                    demande_id=demande_affectee.pk,
                    agent_id=agent1.pk,
                    responsable=responsable,
                    motif="Tournée du matin",
                )

                demande_partielle = DemandeService.soumettre(
                    user=client_user,
                    point_depot_id=point_campus.pk,
                    lignes=[{"boisson": biere_blonde, "quantite": 10}],
                    commentaire="Commande de démonstration partiellement livrée.",
                )
                DemandeService.affecter(
                    demande_id=demande_partielle.pk,
                    agent_id=agent1.pk,
                    responsable=responsable,
                    motif="Tournée du matin",
                )
                DemandeService.demarrer(
                    demande_id=demande_partielle.pk,
                    agent_user=agent1_user,
                )
                affectation = demande_partielle.affectations.get(
                    date_fin__isnull=True
                )
                ligne_partielle = demande_partielle.lignes.get(
                    boisson=biere_blonde
                )
                depot_partiel = DepotService.enregistrer(
                    agent_user=agent1_user,
                    affectation_id=affectation.pk,
                    lignes=[
                        {
                            "ligne_demande_id": ligne_partielle.pk,
                            "quantite": 8,
                        }
                    ],
                )
                PaiementService.encaisser(
                    agent_user=agent1_user,
                    depot_id=depot_partiel.pk,
                    montant=20000,
                    mode=Paiement.Mode.ESPECES,
                    reference="DEMO-PARTIEL",
                )

                demande_livree = DemandeService.soumettre(
                    user=client_user,
                    point_depot_id=point_awa.pk,
                    lignes=[{"boisson": soda, "quantite": 6}],
                    commentaire="Commande de démonstration livrée.",
                )
                DemandeService.affecter(
                    demande_id=demande_livree.pk,
                    agent_id=agent2.pk,
                    responsable=responsable,
                    motif="Tournée de l'après-midi",
                )
                DemandeService.demarrer(
                    demande_id=demande_livree.pk,
                    agent_user=agent2_user,
                )
                affectation_livree = demande_livree.affectations.get(
                    date_fin__isnull=True
                )
                ligne_livree = demande_livree.lignes.get(boisson=soda)
                depot_livre = DepotService.enregistrer(
                    agent_user=agent2_user,
                    affectation_id=affectation_livree.pk,
                    lignes=[
                        {
                            "ligne_demande_id": ligne_livree.pk,
                            "quantite": 6,
                        }
                    ],
                )
                PaiementService.encaisser(
                    agent_user=agent2_user,
                    depot_id=depot_livre.pk,
                    montant=15000,
                    mode=Paiement.Mode.MOBILE_MONEY,
                    reference="DEMO-MOBILE",
                )

                depot_direct = DepotService.enregistrer(
                    agent_user=agent2_user,
                    point_depot_id=point_palmier.pk,
                    lignes=[
                        {"boisson_id": eau.pk, "quantite": 3},
                        {"boisson_id": jus.pk, "quantite": 2},
                    ],
                )
                PaiementService.encaisser(
                    agent_user=agent2_user,
                    depot_id=depot_direct.pk,
                    montant=depot_direct.montant,
                    mode=Paiement.Mode.ESPECES,
                    reference="DEMO-DIRECT",
                )

        self.stdout.write(self.style.SUCCESS("Jeu de démonstration disponible."))
        self.stdout.write(
            "Comptes : demo_responsable, demo_client, demo_agent1, demo_agent2"
        )
        self.stdout.write(f"Mot de passe : {password}")
        if nouveaux_comptes:
            for user, device, codes in nouveaux_comptes:
                self.stdout.write(f"\n{user.username} — URI TOTP : {device.config_url}")
                if codes:
                    self.stdout.write(
                        "Codes de secours : " + ", ".join(codes)
                    )
        else:
            self.stdout.write("Comptes déjà présents : aucun nouvel enrôlement.")
        self.stdout.write(
            "Relancer la commande ne duplique ni les comptes, ni les demandes."
        )
