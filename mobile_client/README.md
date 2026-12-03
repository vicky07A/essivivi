# Application client ESSIVIVI

Application Flutter du client ESSIVIVI : connexion sécurisée 2FA, consultation du
catalogue, création et suivi des demandes de livraison.

## Fonctionnalités

- Connexion en deux étapes : mot de passe puis code TOTP (`/auth/login/`, `/auth/verify-otp/`).
- Renouvellement automatique du jeton d'accès et déconnexion.
- Liste des demandes avec filtres par statut, pagination et actualisation par glissement.
- Détail d'une demande, lignes commandées, total et annulation tant que la demande est `SOUMISE`.
- Nouvelle demande : choix d'un point de dépôt, sélection des boissons et des quantités.
- Catalogue des boissons et des points de dépôt du client.
- Profil et déconnexion.

## Configuration de l'API

L'URL de base se règle avec `--dart-define` :

```powershell
flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8000/api/v1
```

Sans valeur explicite :

- émulateur Android : `http://10.0.2.2:8000/api/v1` ;
- autres plateformes : `http://localhost:8000/api/v1`.

Démarrer le serveur Django avec `manage.py runserver 0.0.0.0:8000` pour qu'un
appareil du réseau local puisse le joindre.

## Commandes

```powershell
flutter pub get
flutter analyze
flutter test
flutter run
```

Pour essayer dans Chrome pendant le développement (API locale en HTTP, CORS) :

```powershell
flutter run -d chrome --web-browser-flag "--disable-web-security"
```

## Remarques

- Le trafic HTTP en clair n'est autorisé que pour le développement local
  (`usesCleartextTraffic` Android, `NSAllowsLocalNetworking` iOS). Utiliser HTTPS en production.
- Les jetons sont conservés dans `shared_preferences` pour ce projet pédagogique ;
  une application de production utiliserait un stockage sécurisé natif.
