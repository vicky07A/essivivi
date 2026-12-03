# ESSIVIVI — support de soutenance

## 1. Pitch

ESSIVIVI SARL distribue des boissons à des bars, restaurants et cafétérias.
La plateforme couvre le cycle complet : le client commande depuis son téléphone,
le responsable affecte la demande, l'agent livre et encaisse sur le terrain, le
responsable suit les ventes dans un rapport filtrable.

Trois interfaces, un seul backend :

- application Flutter **client** ;
- application Flutter **agent** ;
- espace web **responsable** + API REST.

## 2. Architecture

```text
Flutter client ─┐
Flutter agent ──┼── HTTPS/JSON ──> Django REST Framework ──> PostgreSQL
Web responsable ┘                         │
                                          ├── services métier transactionnels
                                          ├── authentification 2FA + JWT
                                          ├── idempotence des écritures mobiles
                                          └── journal d'audit
```

Points clés :

- Django 5.2, DRF, Simple JWT, django-otp, drf-spectacular.
- Modèles séparés par domaine : `accounts`, `catalogue`, `commandes`,
  `livraisons`, `tableau_de_bord`, `audit`.
- Services métier dans `services.py` avec `transaction.atomic()` et
  `select_for_update()` pour les transitions et les soldes.
- Prix figés à la demande puis au dépôt.
- Idempotence par clé et empreinte SHA-256 pour les dépôts et paiements.
- 2FA TOTP avec codes de secours à usage unique.
- Audit sans secret : ni mot de passe, ni jeton, ni code TOTP.

## 3. Démonstration conseillée (10 minutes)

1. **Connexion client** : montrer le mot de passe puis le code TOTP.
2. **Catalogue** : sélectionner un point de dépôt et plusieurs boissons.
3. **Demande** : créer une demande de 10 casiers, montrer le statut `SOUMISE`.
4. **Responsable** : se connecter sur `/responsable/`, affecter la demande à un
   agent, montrer l'événement d'historique.
5. **Agent** : se connecter, démarrer la livraison.
6. **Dépôt partiel** : livrer 8 casiers, montrer le statut `PARTIELLE` et le
   reste à livrer.
7. **Encaissement** : saisir 20 000 F, montrer le reste à payer.
8. **Idempotence** : renvoyer la même requête avec la même clé, montrer
   `Idempotent-Replayed: true` et l'absence de doublon.
9. **Rapport** : filtrer par période, agent et point, montrer chiffre
   d'affaires, encaissements et classement des points.
10. **Audit** : ouvrir l'administration Django et montrer les traces.

## 4. Ce qu'il faut savoir défendre

### Pourquoi un défi 2FA avant le JWT ?

Le mot de passe seul ne suffit pas. Le premier appel renvoie un défi signé à
usage unique ; les jetons JWT ne sont émis qu'après validation du TOTP ou d'un
code de secours.

### Pourquoi figer les prix ?

Le catalogue peut évoluer. Une demande et un dépôt doivent conserver le prix
applicable au moment de l'opération pour que les montants historiques restent
cohérents.

### Comment éviter les doubles écritures ?

Les applications mobiles envoient `Idempotency-Key`. Le serveur mémorise
l'empreinte de la requête et la réponse. Même clé + même contenu = rejeu de la
réponse ; même clé + contenu différent = `409`.

### Comment éviter les dépassements concurrents ?

Les services verrouillent la demande ou le dépôt (`select_for_update`) puis
recalculent les cumuls dans la transaction avant d'écrire. Une deuxième écriture
incompatible est rejetée.

### Pourquoi un journal d'audit séparé de l'historique des demandes ?

`EvenementDemande` raconte le cycle métier d'une demande. `JournalAudit` couvre
plus large : accès, échecs, référentiels, dépôts, paiements. Les deux sont
complémentaires.

### Pourquoi PostgreSQL en production ?

Transactions, contraintes, index, `jsonb` et verrous de lignes. SQLite reste
pratique pour le développement local et les tests rapides.

## 5. Répartition du travail (exemple à adapter)

| Domaine | Contenu |
|---|---|
| Backend | Modèles, migrations, services, API, web, 2FA, audit, rapport |
| Mobile client | Authentification, catalogue, demandes, suivi |
| Mobile agent | Missions, dépôts, ventes directes, encaissements |
| Données | MCD/MLD/MPD, jeu de démonstration, sauvegarde |
| Qualité | Tests backend et Flutter, recette, documentation |

## 6. Questions probables

| Question | Réponse courte |
|---|---|
| Où sont les règles métier ? | Dans les services (`DemandeService`, `DepotService`, `PaiementService`), pas dans les vues. |
| Que se passe-t-il si l'agent livre plus que demandé ? | `QuantiteDepassee`, réponse 409, transaction annulée. |
| Peut-on payer plus que le dépôt ? | Non, `MontantDepasse`, réponse 409. |
| Qui peut annuler ? | Le client propriétaire avant affectation ; le responsable avec motif et avant tout dépôt. |
| Comment sont protégés les secrets ? | Hash Django, TOTP, codes de secours, audit filtré, secrets hors dépôt Git. |
| Comment est calculé le chiffre d'affaires ? | Somme des lignes de dépôt à leur prix figé, sur la date du dépôt. |
| Et les encaissements ? | Somme des paiements sur leur date d'encaissement. |
| Comment déployer ? | `docker compose up -d --build`, migrations et collectstatic automatiques, Gunicorn + WhiteNoise. |

## 7. Limites et perspectives

- Synchronisation hors ligne des tournées.
- Gestion de stock et alertes de réapprovisionnement.
- Paiement en ligne et rapprochement automatique.
- Optimisation des tournées et application de cartographie avancée.
- Export PDF/Excel des rapports.
- Supervision et rotation des journaux.
