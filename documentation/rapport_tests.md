# ESSIVIVI — rapport de tests

## 1. Commandes exécutées

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test

cd ..\mobile_client
flutter analyze
flutter test

cd ..\mobile_agent
flutter analyze
flutter test
```

## 2. Résultats de référence

| Périmètre | Commande | Résultat |
|---|---|---|
| Backend Django | `manage.py test` | **135 tests OK** |
| Application client | `flutter test` | **8 tests OK** |
| Application agent | `flutter test` | **6 tests OK** |
| Analyse Flutter | `flutter analyze` (les deux apps) | aucun problème |
| Contrôle Django | `manage.py check` | aucun problème |
| Schéma OpenAPI | `manage.py spectacular` | aucun avertissement |

Le backend utilise `django.test.TestCase` et `APITestCase` sur une base SQLite
en mémoire pour les tests. Les tests Flutter utilisent `flutter_test` et
`MockClient` pour l'API.

## 3. Couverture fonctionnelle backend

### Authentification et comptes

- `accounts/tests.py` : mot de passe, défi 2FA, TOTP, codes de secours,
  anti-rejeu, limitation des tentatives, comptes désactivés, enrôlement.
- Provisionnement d'un compte client ou agent avec appareil TOTP et codes de
  secours.
- Refus d'accès aux espaces et API selon le rôle.

### Catalogue

- `catalogue/tests.py` : création et validation des boissons, points de dépôt,
  contraintes de coordonnées, visibilité des points actifs.
- Formulaires web de création, modification et activation/désactivation.

### Demandes

- `commandes/tests.py` : références uniques, contraintes de lignes, affectation
  ouverte unique, historique des événements.
- `commandes/test_services.py` : soumission, affectation, réaffectation,
  démarrage, annulation client/responsable, clôture partielle, refus d'accès,
  transitions invalides.
- `commandes/test_api.py` : permissions, filtrage par rôle, création, actions,
  codes HTTP 400/403/409, pagination.

### Livraisons et encaissements

- `livraisons/tests.py` : dépôts liés et ventes directes, cumuls, livraison
  partielle/complète, dépassement de quantité, mauvais agent, affectation
  fermée, prix figés, paiements partiels/complets, dépassement de montant,
  idempotence service et API, filtres et visibilités.
- Vérification du statut `LIVREE` ou `PARTIELLE` après dépôt et de l'événement
  associé.
- Refus d'annulation d'une demande après un dépôt.

### Espace web responsable

- `commandes/test_web.py` : connexion 2FA par session, refus des rôles non
  responsables, dashboard, détail, affectation, annulation, clôture, affichage
  des dépôts et encaissements, création de référentiels et de comptes.

### Tableau de bord

- `tableau_de_bord/tests.py` : agrégats globaux, quantités par boisson,
  chiffre d'affaires et encaissements par jour, classement des points,
  résultats des agents, filtres période/agent/point, dates inversées.
- Accès web réservé au responsable et API `/api/v1/rapports/` protégée.

### Audit

- `audit/tests.py` : création d'entrées avec objet et adresse IP, retrait des
  clés sensibles (`password`, `token`, `secret`, `otp`), IP invalide ignorée,
  audit des transitions de demande.
- Les connexions, échecs, déconnexions, changements de référentiel, dépôts et
  encaissements sont tracés dans `JournalAudit`.

### Jeu de démonstration

- `commandes/test_demo.py` : création des comptes, du catalogue, des points,
  des demandes à plusieurs états, des dépôts, des paiements et des traces
  d'audit.
- La commande `charger_demo` est idempotente : un second appel ne duplique ni
  les comptes, ni les référentiels, ni les demandes.

## 4. Couverture fonctionnelle mobile

### Application client

- Modèles : statuts, montants, lignes, sérialisation.
- `ApiClient` : en-tête Bearer, rafraîchissement, erreurs.
- Écran de connexion : validation et déclenchement du défi 2FA.
- Parcours : catalogue, création de demande, suivi, annulation.

### Application agent

- `ApiClient` : Bearer et `Idempotency-Key`.
- Modèles : `Demande`, `Depot`, `Paiement`, clé d'idempotence.
- Écran de connexion : espace réservé aux agents.
- Parcours : missions, démarrage, dépôt lié, vente directe, encaissement,
  historique.

## 5. Scénarios de recette du cahier des charges

| Scénario | Résultat |
|---|---|
| Demande de 10 casiers, 8 livrés | `PARTIELLE`, 24 000 F facturés, reste à livrer 2 |
| Paiement partiel de 20 000 F | Reste à encaisser 4 000 F |
| Renvoi avec la même clé d'idempotence | Aucun doublon de dépôt ni de paiement |
| Deux écritures dépassant ensemble le solde | La seconde est rejetée après recalcul verrouillé |
| Paiement différé | Chiffre d'affaires à la date du dépôt, encaissement à la date du paiement |
| Annulation après dépôt | Refusée pour le responsable |
| Accès client à l'espace responsable | 403 |
| Compte sans TOTP | Connexion refusée, message explicite |
| Sauvegarde/restauration | Procédure `pg_dump`/`pg_restore` documentée et scriptée |

## 6. Limites connues

- Les tests backend tournent sur SQLite en mémoire ; la parité PostgreSQL est
  vérifiée par la configuration Docker et les contraintes standard Django, mais
  la suite n'est pas rejouée automatiquement sur PostgreSQL dans ce dépôt.
- Le build Windows des applications Flutter n'est pas validé localement
  (Visual Studio/Developer Mode) ; les builds Web et l'analyse statique le sont.
- La synchronisation hors ligne, la gestion de stock et le paiement en ligne
  sont hors périmètre de la version initiale.
