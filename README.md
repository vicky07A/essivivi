# ESSIVIVI SARL — Plateforme de distribution de boissons

Plateforme de **demande, de livraison et de suivi des ventes de boissons** pour ESSIVIVI-Sarl.

Projet IAI-Togo — Programmation Distribuée 2026–2027.

Le système relie :

- **Application client** (Flutter/Android) : connexion 2FA, catalogue, demande de livraison sur un point de dépôt, suivi et annulation.
- **Application agent** (Flutter/Android) : missions affectées, départ en livraison, saisie des dépôts et des encaissements.
- **Espace web responsable** (Django templates) : gestion des comptes, clients, points, boissons, affectation des demandes et tableau de bord.
- **Serveur Python/Django** : API REST versionnée, logique métier, accès unique à PostgreSQL.

Le cahier des charges complet est dans [`docs/cahier_des_charges_essivivi.md`](docs/cahier_des_charges_essivivi.md).

## Sommaire

- [Stack technique](#stack-technique)
- [Arborescence](#arborescence)
- [Prérequis](#prérequis)
- [Démarrage du backend](#démarrage-du-backend)
- [Variables d'environnement](#variables-denvironnement)
- [Applications Django](#applications-django)
- [Cycle de vie d'une demande](#cycle-de-vie-dune-demande)
- [API](#api)
- [Applications mobiles](#applications-mobiles)
- [Déploiement Docker](#déploiement-docker)
- [Documentation](#documentation)
- [Tests](#tests)
- [Lots de livraison](#lots-de-livraison)

## Stack technique

| Brique | Technologie |
|---|---|
| Serveur | Python 3.12+, Django 5.2 LTS |
| API mobile | Django REST Framework, JSON sur HTTPS, préfixe `/api/v1/` |
| Authentification | `django-otp` (TOTP) + `djangorestframework-simplejwt` |
| Base de données | PostgreSQL 16+ via `psycopg[binary]` |
| Documentation API | `drf-spectacular` (Swagger/OpenAPI) |
| Mobile | Flutter / Dart (Android) |
| Web | Templates Django, HTML, CSS, Bootstrap |

## Arborescence

```text
essivivi/
├── backend/
│   ├── manage.py
│   ├── config/            # settings, urls, wsgi, asgi
│   ├── accounts/          # User, Client, Agent, 2FA
│   ├── catalogue/         # Boisson, PointDepot
│   ├── commandes/         # Demande, LigneDemande, Affectation, EvenementDemande
│   ├── livraisons/        # Depot, LigneDepot, Paiement
│   ├── tableau_de_bord/   # DashboardView, RapportService
│   ├── audit/             # JournalAudit
│   ├── templates/
│   ├── static/
│   ├── scripts/           # entrypoint Docker
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
├── mobile_client/         # Application Flutter client
├── mobile_agent/          # Application Flutter agent
├── scripts/               # sauvegarde/restauration PostgreSQL
├── documentation/         # MCD/MLD/MPD, déploiement, tests, soutenance
├── docker-compose.yml
├── .env.docker.example
└── docs/                  # cahier des charges (ignoré par Git)
```

## Prérequis

- Python 3.12 ou supérieur
- PostgreSQL 16 ou supérieur (base et utilisateur créés)
- Flutter SDK (pour les applications mobiles)
- Git

## Démarrage du backend

Depuis `essivivi/` (PowerShell) :

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env    # puis renseigner les valeurs
```

Créer la base et l'utilisateur PostgreSQL, puis appliquer les migrations :

```powershell
.\.venv\Scripts\python.exe manage.py makemigrations
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

Sous Linux/macOS, remplacer `.\.venv\Scripts\python.exe` par `.venv/bin/python`.

### Provisionner un compte

Les comptes ne sont pas créés via l'API : le responsable les provisionne. La commande crée le compte, son profil (`Client` ou `Agent`), un appareil TOTP confirmé (URI à ajouter dans une application d'authentification) et des codes de secours à usage unique.

```powershell
.\.venv\Scripts\python.exe manage.py provisionner_compte `
  --username responsable --password "MotDePasse!2026" --role RESPONSABLE
.\.venv\Scripts\python.exe manage.py charger_demo
.\.venv\Scripts\python.exe manage.py runserver
```

`charger_demo` crée des comptes de démonstration (`demo_responsable`,
`demo_client`, `demo_agent1`, `demo_agent2`, mot de passe `Demo!2026`), un
catalogue, des points, des demandes à plusieurs états, des dépôts et des
encaissements. La commande est idempotente.

Le rôle `AGENT` requiert `--matricule`, le rôle `CLIENT` accepte `--raison-sociale`, `--telephone` et `--adresse`. Renseigner `DB_ENGINE=sqlite` dans `.env` permet de développer sans PostgreSQL.

## Variables d'environnement

Le fichier `.env` (non versionné) est lu au démarrage. Voir `.env.example`.

| Variable | Rôle |
|---|---|
| `SECRET_KEY` | Clé secrète Django |
| `DEBUG` | `True` en développement, `False` en production |
| `ALLOWED_HOSTS` | Hôtes autorisés, séparés par des virgules |
| `DB_ENGINE` | `postgresql` (défaut) ou `sqlite` pour un développement local sans PostgreSQL |
| `DB_NAME` | Nom de la base PostgreSQL |
| `DB_USER` | Utilisateur PostgreSQL |
| `DB_PASSWORD` | Mot de passe PostgreSQL |
| `DB_HOST` | Hôte PostgreSQL |
| `DB_PORT` | Port PostgreSQL |

## Applications Django

| Module | Responsabilités |
|---|---|
| `accounts` | `User` (rôles `CLIENT` / `AGENT` / `RESPONSABLE`), `Client`, `Agent`, authentification 2FA |
| `catalogue` | `Boisson`, `PointDepot` et leurs référentiels |
| `commandes` | `Demande`, `LigneDemande`, `Affectation`, `EvenementDemande` |
| `livraisons` | `Depot`, `LigneDepot`, `Paiement` |
| `tableau_de_bord` | Agrégations et rapports (ventes, encaissements, agents) |
| `audit` | `JournalAudit` — traçabilité des opérations sensibles |

## Cycle de vie d'une demande

```text
SOUMISE ──affecter──▶ AFFECTEE ──démarrer──▶ EN_LIVRAISON ──dépôt partiel──▶ PARTIELLE
   │                                                                              │
   │ annulation client                    dépôt complet                          │ clôture responsable
   ▼                                              ▼                               ▼
ANNULEE                                        LIVREE                    CLOTUREE_PARTIELLE
```

Le prix unitaire est **figé à la soumission**. Les montants sont des entiers en **XOF**. Un paiement est imputé à un dépôt et ne peut dépasser son montant.

## API

Préfixe commun : `/api/v1/`.

| Méthode et chemin | Rôle |
|---|---|
| `POST /auth/login/` | Vérifie les identifiants, renvoie un défi 2FA |
| `POST /auth/verify-otp/` | Valide le code TOTP, émet les jetons JWT |
| `POST /auth/refresh/` | Renouvelle le jeton d'accès |
| `POST /auth/logout/` | Révoque le jeton de renouvellement |
| `GET /boissons/`, `GET /points-depot/` | Catalogue actif |
| `GET, POST /demandes/` | Liste filtrée par rôle / création d'une demande |
| `GET /demandes/{id}/` | Détail selon le périmètre |
| `POST /demandes/{id}/annuler/` | Annulation selon rôle et état |
| `POST /demandes/{id}/demarrer/` | Départ en livraison par l'agent affecté |
| `GET /depots/`, `GET /depots/{id}/` | Dépôts filtrés selon le rôle (client, agent, responsable) |
| `POST /depots/` | Saisie d'un dépôt lié à une affectation ou vente directe |
| `POST /depots/{id}/paiements/` | Encaissement sur un dépôt par son agent auteur |
| `GET /rapports/` | Agrégats de ventes et encaissements (responsable) |

Les écritures mobiles (`POST /depots/`, `POST /depots/{id}/paiements/`) acceptent
l'en-tête `Idempotency-Key`. Une même clé avec le même contenu renvoie le résultat
initial ; avec un contenu différent, le serveur répond `409`. Les réponses de
rejeu portent l'en-tête `Idempotent-Replayed: true`.

`GET /rapports/` accepte les filtres `date_debut`, `date_fin`, `agent` et
`point` (identifiants). Les montants sont des entiers en XOF.

Documentation interactive (Swagger) : `/api/docs/`, schéma OpenAPI : `/api/schema/`.

## Espace web responsable

Disponible sur `/responsable/`, avec connexion par mot de passe **puis code 2FA** (session Django). Réservé au rôle `RESPONSABLE` :

- suivi et filtrage des demandes, détail, affectation à un agent, annulation et clôture partielle ;
- rapport filtrable par période, agent et point : dépôts, quantités, chiffre d'affaires, encaissements, classement des points et résultats des agents ;
- gestion des boissons et des points de dépôt (création, modification, activation/désactivation) ;
- gestion des comptes (création avec enrôlement TOTP + codes de secours, activation/désactivation).

Le journal d'audit (`JournalAudit`) est consultable dans l'administration Django.
Il trace les connexions, les échecs, les changements de référentiel, les transitions
de demande, les dépôts et les encaissements, sans stocker de mot de passe, jeton ou
secret TOTP.

## Applications mobiles

### Application client (`mobile_client/`)

Flutter 3.41 / Dart 3.11. L'application couvre le parcours client de bout en bout :

- connexion 2FA (mot de passe puis code TOTP), renouvellement et révocation des jetons JWT ;
- liste des demandes filtrable par statut, pagination, détail et annulation d'une demande `SOUMISE` ;
- création d'une demande sur un point de dépôt avec sélection des boissons et quantités ;
- catalogue des boissons et des points de dépôt, profil et déconnexion.

```powershell
cd mobile_client
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1
flutter analyze
flutter test
```

L'URL par défaut est `http://10.0.2.2:8000/api/v1` sur émulateur Android et
`http://localhost:8000/api/v1` ailleurs. Démarrer le backend avec
`manage.py runserver 0.0.0.0:8000` pour un appareil physique. Le détail est dans
[`mobile_client/README.md`](mobile_client/README.md).

### Application agent (`mobile_agent/`)

Flutter 3.41 / Dart 3.11. L'application couvre le parcours de l'agent de livraison :

- connexion 2FA et renouvellement automatique des jetons JWT ;
- liste des missions affectées, filtrable par statut, avec avancement des quantités livrées ;
- détail d'une mission : point de dépôt, coordonnées, ouverture dans la carte, démarrage de la livraison ;
- saisie d'un dépôt lié à l'affectation, avec quantités restantes et clé d'idempotence ;
- vente directe sur le terrain sur un point de dépôt, au prix du catalogue ;
- encaissement partiel ou total d'un dépôt (espèces, Mobile Money, virement, chèque) ;
- historique des dépôts et détail des lignes et paiements.

```powershell
cd mobile_agent
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1
flutter analyze
flutter test
```

Le détail est dans [`mobile_agent/README.md`](mobile_agent/README.md).

## Déploiement Docker

Le `docker-compose.yml` démarre PostgreSQL et le backend Django (migrations,
`collectstatic`, Gunicorn, WhiteNoise) :

```powershell
Copy-Item .env.docker.example .env
docker compose up -d --build
docker compose exec backend python manage.py provisionner_compte `
  --username responsable --password "MotDePasse!2026" --role RESPONSABLE
docker compose exec backend python manage.py charger_demo
```

L'application est exposée sur `http://localhost:8000/`. Les scripts
`scripts/backup.ps1` et `scripts/restore.ps1` sauvegardent et restaurent la base
PostgreSQL. Le guide complet est dans
[`documentation/deploiement.md`](documentation/deploiement.md).

## Documentation

- [`documentation/mcd_mld_mpd.md`](documentation/mcd_mld_mpd.md) : modèle de
  données, cardinalités et schéma PostgreSQL.
- [`documentation/deploiement.md`](documentation/deploiement.md) : installation,
  Docker, variables d'environnement, sauvegarde et dépannage.
- [`documentation/rapport_tests.md`](documentation/rapport_tests.md) : résultats
  des tests et scénarios de recette.
- [`documentation/soutenance.md`](documentation/soutenance.md) : support de
  démonstration et questions fréquentes.
- Swagger : `/api/docs/` ; schéma OpenAPI : `/api/schema/`.

## Tests

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py test

cd ..\mobile_client
flutter test

cd ..\mobile_agent
flutter test
```

État de référence : **135 tests backend**, **8 tests client** et **6 tests agent**
au vert. Le détail est dans
[`documentation/rapport_tests.md`](documentation/rapport_tests.md).

## Lots de livraison

| Lot | Contenu |
|---|---|
| 1 · Socle | Projet Django, PostgreSQL, `User`, profils, 2FA |
| 2 · Demandes | Catalogue, soumission client, affectation responsable |
| 3 · Livraison | Dépôts, encaissements, suivi client |
| 4 · Rapport et déploiement | Tableau de bord, audit, OpenAPI, Docker, sauvegarde, documentation |
