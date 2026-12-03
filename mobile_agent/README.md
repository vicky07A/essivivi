# ESSIVIVI Agent

Application Flutter de l'agent de livraison ESSIVIVI SARL. Elle consomme l'API
Django REST `/api/v1/` et couvre les missions, les dépôts et les encaissements.

## Fonctionnalités

- Connexion 2FA (mot de passe puis code TOTP), jeton JWT et renouvellement automatique.
- Missions affectées à l'agent, filtres par statut, pagination et avancement des quantités.
- Détail d'une mission : point de dépôt, adresse, coordonnées, ouverture dans Google Maps.
- Démarrage d'une mission `AFFECTEE`.
- Saisie d'un dépôt lié à l'affectation avec les quantités restantes et une clé
  d'idempotence stable en cas de nouvel essai.
- Vente directe sur le terrain : choix du point de dépôt, recherche dans le
  catalogue, quantités et prix figés au dépôt.
- Encaissement partiel ou total d'un dépôt : espèces, Mobile Money, virement,
  chèque ou autre.
- Historique des dépôts, détail des lignes, des paiements et du reste à payer.
- Profil et déconnexion.

## Prérequis

- Flutter 3.41 ou supérieur.
- Le backend ESSIVIVI démarré et accessible.
- Un compte `AGENT` provisionné avec `manage.py provisionner_compte`.

## Configuration

L'URL de l'API est définie à la compilation :

```powershell
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000/api/v1
```

Par défaut : `http://10.0.2.2:8000/api/v1` sur émulateur Android,
`http://localhost:8000/api/v1` sur les autres cibles. Pour un téléphone physique,
utiliser l'adresse IP de la machine et démarrer le serveur avec :

```powershell
python manage.py runserver 0.0.0.0:8000
```

## Développement

```powershell
flutter pub get
flutter analyze
flutter test
flutter run
```

Les tests couvrent les modèles, la clé d'idempotence, l'envoi du jeton et de
l'en-tête `Idempotency-Key`, ainsi que l'écran de connexion.

## Organisation

```text
lib/
├── core/          # configuration, client HTTP, jetons, idempotence
├── models/        # Demande, Depot, Paiement, PointDepot, Boisson, User
├── services/      # authentification, missions, dépôts et paiements
├── state/         # état d'authentification
├── screens/       # connexion, missions, dépôts, profil
├── utils/         # formats FCFA et dates
└── widgets/       # badge de statut, états vides et erreurs
```
