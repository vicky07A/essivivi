# ESSIVIVI — MCD, MLD et MPD

Ce document décrit le modèle de données effectivement implémenté dans le backend
Django (`backend/*/models.py`) et les migrations correspondantes.

## 1. MCD logique

```mermaid
erDiagram
    USER ||--o| CLIENT : "profil"
    USER ||--o| AGENT : "profil"
    USER ||--o{ AFFECTATION : "responsable"
    USER ||--o{ EVENEMENT_DEMANDE : "auteur"
    USER ||--o{ JOURNAL_AUDIT : "auteur"
    USER ||--o{ CLE_IDEMPOTENCE : "proprietaire"

    CLIENT ||--o{ POINT_DEPOT : "possede"
    POINT_DEPOT ||--o{ DEMANDE : "recoit"
    DEMANDE ||--o{ LIGNE_DEMANDE : "contient"
    BOISSON ||--o{ LIGNE_DEMANDE : "est demandee"
    DEMANDE ||--o{ AFFECTATION : "est affectee"
    AGENT ||--o{ AFFECTATION : "prend en charge"
    DEMANDE ||--o{ EVENEMENT_DEMANDE : "historise"

    AFFECTATION ||--o{ DEPOT : "produit"
    POINT_DEPOT ||--o{ DEPOT : "localise"
    AGENT ||--o{ DEPOT : "realise"
    DEPOT ||--o{ LIGNE_DEPOT : "contient"
    BOISSON ||--o{ LIGNE_DEPOT : "est livree"
    LIGNE_DEMANDE ||--o{ LIGNE_DEPOT : "couvre"
    DEPOT ||--o{ PAIEMENT : "est paye"
    AGENT ||--o{ PAIEMENT : "encaisse"
```

### Cardinalités MERISE

| Association | Cardinalités | Règle |
|---|---|---|
| `User` — `Client` | 1,1 — 0,1 | Un compte client possède au plus un profil client. |
| `User` — `Agent` | 1,1 — 0,1 | Un compte agent possède au plus un profil agent. |
| `Client` — `PointDepot` | 1,N — 1,1 | Un point appartient à un seul client. |
| `PointDepot` — `Demande` | 1,N — 1,1 | Une demande vise un point unique. |
| `Demande` — `LigneDemande` | 1,N — 1,1 | Une demande contient au moins une ligne à la soumission. |
| `Boisson` — `LigneDemande` | 1,N — 1,1 | Une boisson apparaît au plus une fois par demande. |
| `Demande` — `Affectation` | 1,N — 1,1 | L'historique des affectations est conservé ; une seule affectation ouverte par demande. |
| `Agent` — `Affectation` | 1,N — 1,1 | Un agent peut recevoir plusieurs affectations. |
| `Demande` — `EvenementDemande` | 1,N — 1,1 | Chaque transition d'état est journalisée. |
| `Affectation` — `Depot` | 1,N — 0,1 | Un dépôt lié référence l'affectation ouverte ; un dépôt direct n'en a pas. |
| `PointDepot` — `Depot` | 1,N — 1,1 | Tout dépôt est localisé sur un point. |
| `Depot` — `LigneDepot` | 1,N — 1,1 | Un dépôt contient au moins une ligne à la création. |
| `LigneDemande` — `LigneDepot` | 1,N — 0,1 | Une ligne de dépôt peut couvrir une ligne de demande, ou être une vente directe. |
| `Depot` — `Paiement` | 1,N — 1,1 | Les encaissements sont rattachés au dépôt. |
| `User` — `JournalAudit` | 1,N — 0,1 | L'auteur peut être absent pour un échec de connexion. |

## 2. MLD relationnel

Les clés primaires sont des `bigint` auto-incrémentés (`BigAutoField`).
Les montants sont des entiers en XOF. Les horodatages sont stockés en UTC
(`USE_TZ=True`, fuseau applicatif `Africa/Lome`).

### `accounts_user`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `username` | varchar(150) | unique, obligatoire |
| `password` | varchar(128) | hash Django |
| `first_name`, `last_name`, `email` | varchar | selon `AbstractUser` |
| `role` | varchar(20) | `CLIENT`, `AGENT`, `RESPONSABLE` |
| `is_active`, `is_staff`, `is_superuser` | boolean | selon Django |

### `accounts_client`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `user_id` | bigint | FK `accounts_user`, unique, `PROTECT` |
| `raison_sociale` | varchar(200) | obligatoire |
| `telephone`, `adresse` | varchar/text | facultatifs |

### `accounts_agent`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `user_id` | bigint | FK `accounts_user`, unique, `PROTECT` |
| `matricule` | varchar(50) | unique |

### `catalogue_boisson`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `code` | varchar(50) | unique |
| `nom` | varchar(150) | obligatoire |
| `type` | varchar(50) | obligatoire |
| `unite_vente` | varchar(50) | obligatoire |
| `prix_unitaire` | integer | `>= 0` |
| `actif` | boolean | défaut `true` |
| `created_at`, `updated_at` | timestamptz | automatiques |

### `catalogue_pointdepot`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `client_id` | bigint | FK `accounts_client`, `PROTECT` |
| `nom` | varchar(150) | obligatoire |
| `type` | varchar(20) | `BAR`, `RESTAURANT`, `CAFETERIA`, `AUTRE` |
| `adresse` | text | obligatoire |
| `latitude` | numeric(9,6) | `-90..90` |
| `longitude` | numeric(9,6) | `-180..180` |
| `actif` | boolean | défaut `true` |
| `created_at`, `updated_at` | timestamptz | automatiques |

Contrainte : `pointdepot_coordonnees_valides`.

### `commandes_demande`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `reference` | varchar(32) | unique, `DEM-` + 10 hex |
| `point_depot_id` | bigint | FK `catalogue_pointdepot`, `PROTECT` |
| `statut` | varchar(20) | `SOUMISE`, `AFFECTEE`, `EN_LIVRAISON`, `PARTIELLE`, `LIVREE`, `CLOTUREE_PARTIELLE`, `ANNULEE` |
| `date_soumission` | timestamptz | automatique |
| `commentaire` | text | facultatif |

Index : `demande_statut_idx`, `demande_date_idx`.

### `commandes_lignedemande`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `demande_id` | bigint | FK `commandes_demande`, `CASCADE` |
| `boisson_id` | bigint | FK `catalogue_boisson`, `PROTECT` |
| `quantite` | integer | `> 0` |
| `prix_unitaire` | integer | `>= 0`, figé à la soumission |

Contraintes : `lignedemande_boisson_unique`, `lignedemande_quantite_positive`,
`lignedemande_prix_positif`.

### `commandes_affectation`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `demande_id` | bigint | FK `commandes_demande`, `PROTECT` |
| `agent_id` | bigint | FK `accounts_agent`, `PROTECT` |
| `responsable_id` | bigint | FK `accounts_user`, `PROTECT` |
| `date_debut` | timestamptz | automatique |
| `date_fin` | timestamptz | nullable |
| `motif` | text | facultatif |

Contrainte partielle : `affectation_ouverte_unique` sur `demande_id` lorsque
`date_fin IS NULL`. Index : `affectation_agent_idx`, `affectation_debut_idx`.

### `commandes_evenementdemande`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `demande_id` | bigint | FK `commandes_demande`, `PROTECT` |
| `utilisateur_id` | bigint | FK `accounts_user`, `PROTECT` |
| `etat_precedent` | varchar(20) | nullable/vide |
| `nouvel_etat` | varchar(20) | obligatoire |
| `motif` | text | facultatif |
| `date` | timestamptz | automatique |

Index : `evenement_demande_date_idx`.

### `livraisons_depot`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `point_depot_id` | bigint | FK `catalogue_pointdepot`, `PROTECT` |
| `agent_id` | bigint | FK `accounts_agent`, `PROTECT` |
| `affectation_id` | bigint | FK `commandes_affectation`, `PROTECT`, nullable |
| `date_depot` | timestamptz | défaut `now()` |
| `date_saisie` | timestamptz | automatique |

Index : `depot_date_idx`, `depot_agent_idx`, `depot_point_idx`.

### `livraisons_lignedepot`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `depot_id` | bigint | FK `livraisons_depot`, `CASCADE` |
| `boisson_id` | bigint | FK `catalogue_boisson`, `PROTECT` |
| `ligne_demande_id` | bigint | FK `commandes_lignedemande`, `PROTECT`, nullable |
| `quantite` | integer | `> 0` |
| `prix_unitaire` | integer | `>= 0`, figé au dépôt |

Contraintes : `lignedepot_boisson_unique`, `lignedepot_quantite_positive`,
`lignedepot_prix_positif`.

### `livraisons_paiement`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `depot_id` | bigint | FK `livraisons_depot`, `PROTECT` |
| `agent_id` | bigint | FK `accounts_agent`, `PROTECT` |
| `montant` | integer | `> 0` |
| `mode` | varchar(20) | `ESPECES`, `MOBILE_MONEY`, `VIREMENT`, `CHEQUE`, `AUTRE` |
| `reference` | varchar(100) | facultatif |
| `date_encaissement` | timestamptz | défaut `now()` |
| `date_saisie` | timestamptz | automatique |

Contrainte : `paiement_montant_positif`. Index : `paiement_depot_idx`,
`paiement_date_idx`.

### `livraisons_cleidempotence`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `utilisateur_id` | bigint | FK `accounts_user`, `PROTECT` |
| `action` | varchar(64) | obligatoire |
| `cle` | varchar(128) | obligatoire |
| `empreinte` | varchar(64) | SHA-256 du contenu |
| `code_http` | smallint | `>= 0` |
| `reponse` | jsonb | réponse rejouable |
| `date_creation` | timestamptz | automatique |

Contrainte : `idempotence_cle_unique (utilisateur_id, action, cle)`.

### `audit_journalaudit`

| Colonne | Type | Contraintes |
|---|---|---|
| `id` | bigint | PK |
| `auteur_id` | bigint | FK `accounts_user`, `PROTECT`, nullable |
| `action` | varchar(32) | choix métier |
| `objet_type` | varchar(64) | nom du modèle |
| `objet_id` | varchar(64) | identifiant texte |
| `adresse_ip` | inet/varchar | nullable |
| `metadonnees` | jsonb | secrets retirés |
| `date` | timestamptz | automatique |

Index : `audit_date_idx`, `audit_action_idx`, `audit_objet_idx`.

## 3. MPD PostgreSQL

- Base : `essivivi`, encodage UTF-8.
- Toutes les tables utilisent des clés primaires `bigserial`.
- Les montants sont des `integer` (XOF, pas de centimes).
- Les coordonnées sont des `numeric(9,6)`.
- Les métadonnées d'audit et les réponses idempotentes sont des `jsonb`.
- Les contraintes `CHECK`, `UNIQUE` et les index sont créés par les migrations
  Django (`backend/*/migrations/`).
- Les suppressions sont protégées (`PROTECT`) pour les référentiels et
  l'historique ; seules les lignes de demande et de dépôt suivent leur parent
  (`CASCADE`).

### Ordre de création

1. `accounts_user`
2. `accounts_client`, `accounts_agent`
3. `catalogue_boisson`, `catalogue_pointdepot`
4. `commandes_demande`, `commandes_lignedemande`, `commandes_affectation`,
   `commandes_evenementdemande`
5. `livraisons_depot`, `livraisons_lignedepot`, `livraisons_paiement`,
   `livraisons_cleidempotence`
6. `audit_journalaudit`

Les tables `otp_totp_*`, `otp_static_*`, `auth_*`, `django_session`,
`token_blacklist_*` sont fournies par Django et ses extensions.

## 4. Correspondance avec le cahier des charges

| Élément du cahier | Implémentation |
|---|---|
| Compte, client, agent | `accounts.User`, `Client`, `Agent` |
| Catalogue | `catalogue.Boisson` |
| Points de dépôt | `catalogue.PointDepot` |
| Demande et lignes | `commandes.Demande`, `LigneDemande` |
| Affectation | `commandes.Affectation` |
| Historique des états | `commandes.EvenementDemande` |
| Dépôt et lignes | `livraisons.Depot`, `LigneDepot` |
| Paiement | `livraisons.Paiement` |
| Idempotence mobile | `livraisons.CleIdempotence` |
| Journal d'audit | `audit.JournalAudit` |
