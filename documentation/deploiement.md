# ESSIVIVI — guide d'installation et de déploiement

## 1. Prérequis

- Python 3.13 (ou 3.12+)
- Flutter 3.41 / Dart 3.11 pour les applications mobiles
- PostgreSQL 16+ ou Docker Desktop avec Docker Compose
- Git

## 2. Développement local avec SQLite

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Dans `backend/.env`, passer `DB_ENGINE=sqlite` pour un démarrage sans PostgreSQL,
puis :

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py provisionner_compte `
  --username responsable --password "MotDePasse!2026" --role RESPONSABLE
.\.venv\Scripts\python.exe manage.py charger_demo
.\.venv\Scripts\python.exe manage.py runserver
```

`charger_demo` est idempotente : elle crée les comptes de démonstration
(`demo_responsable`, `demo_client`, `demo_agent1`, `demo_agent2`, mot de passe
`Demo!2026`), le catalogue, les points, des demandes à plusieurs états, des
dépôts et des encaissements. Les URI TOTP des comptes nouvellement créés sont
affichées.

- Espace responsable : `http://localhost:8000/responsable/`
- Documentation API : `http://localhost:8000/api/docs/`

## 3. Déploiement Docker (PostgreSQL + Django)

Le fichier `docker-compose.yml` à la racine démarre :

- `db` : PostgreSQL 17 avec un volume persistant ;
- `backend` : image Python 3.13, migrations, collecte des fichiers statiques et
  serveur Gunicorn.

### Configuration

```powershell
Copy-Item .env.docker.example .env
```

Modifier au minimum `SECRET_KEY` et `DB_PASSWORD`. Le fichier `.env` est ignoré
par Git.

### Démarrage

```powershell
docker compose up -d --build
docker compose logs -f backend
```

Créer le premier responsable :

```powershell
docker compose exec backend python manage.py provisionner_compte `
  --username responsable --password "MotDePasse!2026" --role RESPONSABLE
docker compose exec backend python manage.py charger_demo
```

L'application est disponible sur `http://localhost:8000/`. Les fichiers
statiques sont servis par WhiteNoise ; les médias ne sont pas utilisés.

Le cache est un cache fichier partagé (`/tmp/essivivi-cache`) afin que le défi
2FA émis par un worker Gunicorn soit visible par les autres. Pour plusieurs
répliques du backend, remplacer par Redis ou un cache base de données.

### Arrêt et remise à zéro

```powershell
docker compose down
docker compose down -v
```

`down -v` supprime le volume PostgreSQL : à n'utiliser qu'en développement.

## 4. Variables d'environnement

| Variable | Rôle | Défaut |
|---|---|---|
| `SECRET_KEY` | Clé cryptographique Django | valeur de développement |
| `DEBUG` | Mode debug | `True` |
| `ALLOWED_HOSTS` | Hôtes autorisés, séparés par des virgules | `localhost,127.0.0.1` |
| `CSRF_TRUSTED_ORIGINS` | Origines HTTPS de confiance | vide |
| `DB_ENGINE` | `sqlite` ou `postgresql` | `postgresql` |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Connexion PostgreSQL | `essivivi`, `essivivi`, vide, `localhost`, `5432` |
| `CACHE_BACKEND` | Backend de cache Django | `LocMemCache` |
| `CACHE_LOCATION` | Répertoire du cache fichier (workers Gunicorn) | vide |
| `SECURE_SSL_REDIRECT` | Redirection HTTPS | `False` |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | Cookies HTTPS | `False` |
| `OTP_CHALLENGE_TTL` | Durée du défi 2FA (secondes) | `300` |
| `OTP_LOGIN_MAX_ATTEMPTS` | Tentatives avant blocage temporaire | `5` |

En production derrière un reverse proxy HTTPS, définir au minimum :

```dotenv
DEBUG=False
SECRET_KEY=<valeur aléatoire longue>
ALLOWED_HOSTS=essivivi.example.org
CSRF_TRUSTED_ORIGINS=https://essivivi.example.org
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

Le proxy doit transmettre `X-Forwarded-Proto: https` (déjà pris en compte par
`SECURE_PROXY_SSL_HEADER`).

## 5. Sauvegarde et restauration PostgreSQL

Les scripts utilisent le conteneur `db` de Docker Compose et le format binaire
`pg_dump -Fc`.

### Sauvegarde

```powershell
.\scripts\backup.ps1
```

Exemple avec un nom explicite :

```powershell
.\scripts\backup.ps1 -Output sauvegardes\essivivi_2026-12-03.dump
```

Le fichier `backup_*.dump` est ignoré par Git.

### Restauration

```powershell
.\scripts\restore.ps1 -InputFile sauvegardes\essivivi_2026-12-03.dump
```

La restauration utilise `--clean --if-exists --no-owner`. Elle doit être
planifiée hors période d'utilisation.

### Vérification

```powershell
docker compose exec db psql -U essivivi -d essivivi -c "\dt"
docker compose exec backend python manage.py check
```

## 6. Mise à jour applicative

```powershell
git pull origin develop
docker compose build backend
docker compose up -d backend
docker compose exec backend python manage.py migrate
```

Les migrations sont aussi exécutées automatiquement par
`backend/scripts/entrypoint.sh` au démarrage du conteneur.

## 7. Liste de contrôle avant démonstration

- [ ] `SECRET_KEY` et `DB_PASSWORD` remplacés.
- [ ] `DEBUG=False` et `ALLOWED_HOSTS` renseigné.
- [ ] `docker compose ps` : les deux services sont `healthy`/`running`.
- [ ] `manage.py check` sans erreur.
- [ ] Comptes client, agent et responsable provisionnés avec TOTP.
- [ ] Catalogue, points de dépôt et au moins une demande de démonstration.
- [ ] Sauvegarde récente téléchargée hors du serveur.
- [ ] Applications Flutter configurées avec `API_BASE_URL` accessible depuis le
      téléphone ou l'émulateur.
- [ ] Swagger accessible sur `/api/docs/`.
- [ ] Journal d'audit visible dans l'administration Django.

## 8. Dépannage

| Symptôme | Piste |
|---|---|
| `connection refused` vers PostgreSQL | Vérifier `docker compose ps`, `DB_HOST=db`, mot de passe. |
| Erreur `ALLOWED_HOSTS` | Ajouter le nom de domaine ou l'IP dans `.env`. |
| CSRF refusé derrière HTTPS | Renseigner `CSRF_TRUSTED_ORIGINS` avec le schéma `https://`. |
| 401/403 sur l'API | Vérifier le jeton `Authorization: Bearer`, le rôle et l'expiration. |
| 409 sur un dépôt/paiement | Quantité ou montant dépassé, statut incompatible ou conflit d'idempotence. |
| Pas de QR code TOTP | La commande de provisionnement affiche l'URI `otpauth://` à saisir manuellement. |
