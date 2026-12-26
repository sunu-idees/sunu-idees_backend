# Sunu-Idées — API Django

Sunu-Idées est une boîte à idées collaborative pour les communautés étudiantes. Chacun peut consulter le mur public. Une fois connecté, un membre peut proposer une idée, soutenir une publication et retrouver ses contributions.

**Anonymat sur le mur public** — L’API masque l’identité de l’auteur. Elle conserve le lien avec son compte dans PostgreSQL pour contrôler les droits de modification et de suppression. Le titre et la description restent publics.

[Frontend Angular](https://github.com/sunu-idees/sunu-idees_frontend) · [Installation](#installation-locale) · [Routes](#routes-de-lapi) · [Tests](#tests)

## Application en ligne

L’API REST de Sunu-Idées est déployée sur alwaysdata et communique avec le frontend Angular hébergé sur Netlify.

- [Accéder à l’application](https://sunu-idees-1l5k.netlify.app/)
- [Consulter la documentation Swagger](https://joj-news.alwaysdata.net/sunu-idees/api/docs/)
- [Consulter les catégories au format JSON](https://joj-news.alwaysdata.net/sunu-idees/api/categories/)

## Fonctionnalités

- Inscription par e-mail, connexion JWT, renouvellement des jetons et déconnexion.
- Mur paginé par groupes de quatre idées, avec filtres par catégorie et par statut.
- Choix manuel de la catégorie ou classement automatique à partir du titre et de la description.
- Modification et suppression des idées actives par leur auteur.
- Un « J’aime » par compte et par idée active, avec possibilité de le retirer.
- Gestion des catégories, archivage et restauration des idées depuis l’administration Django.

## Installation locale

Les commandes ci-dessous utilisent PowerShell. L’environnement de développement du projet utilise Python 3.14 et PostgreSQL 19 avec `psql` dans le PATH. Les versions des dépendances Python sont fixées dans [requirements.txt](requirements.txt), dont Django 6.1.4, Django REST Framework 3.18.3 et Simple JWT 5.5.1.

### 1. Préparer le projet

```powershell
git clone https://github.com/sunu-idees/sunu-idees_backend.git
Set-Location sunu-idees_backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 2. Créer les bases PostgreSQL

Pour une première installation, ouvrir une session d’administration PostgreSQL.

```powershell
psql -U postgres -d postgres
```

Exécuter les commandes suivantes dans `psql`. Si le rôle ou les bases existent déjà, ignorer les lignes correspondantes. La commande `\password` demande le mot de passe du rôle sans l’inscrire dans la commande SQL.

```sql
CREATE ROLE sunu_idees_user LOGIN;
\password sunu_idees_user
CREATE DATABASE sunu_idees_db OWNER sunu_idees_user;
CREATE DATABASE test_sunu_idees_db OWNER sunu_idees_user;
\q
```

La base de test séparée permet d’utiliser `--keepdb` sans accorder au rôle applicatif le droit général de créer des bases.

### 3. Configurer Django

Si le fichier `.env` existe déjà, conserver ses valeurs. Sinon, copier le modèle à côté de `manage.py` et générer une clé Django locale.

```powershell
Copy-Item .env.example .env
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Dans `.env`, mettre la clé générée entre guillemets dans `SECRET_KEY`, puis renseigner les paramètres suivants.

| Variable | Valeur en développement |
| --- | --- |
| `DEBUG` | `True` uniquement en local |
| `DB_NAME` | `sunu_idees_db` |
| `DB_USER` | `sunu_idees_user` |
| `DB_PASSWORD` | Mot de passe du rôle applicatif |
| `DB_HOST` | `localhost` |
| `DB_PORT` | `5432` |
| `OPENROUTER_API_KEY` | Clé personnelle pour activer le classement par IA, sinon laisser vide |
| `OPENROUTER_MODEL` | `nvidia/nemotron-3.5-lightning:free` |
| `OPENROUTER_FALLBACK_MODEL` | `openrouter/free` |
| `OPENROUTER_URL` | `https://openrouter.ai/api/v1/chat/completions` |

Ne jamais publier le fichier `.env`, les clés ou les jetons JWT. Seul [.env.example](.env.example) sert de modèle partagé.

### 4. Initialiser et démarrer le serveur

```powershell
python manage.py check --database default
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Ouvrir [l’administration Django](http://127.0.0.1:8000/admin/) avec le compte créé. Ajouter les catégories actives manquantes **Pédagogie**, **Amélioration technique**, **Vie de campus** et **Événement**. Respecter l’orthographe de la catégorie de secours « Amélioration technique ».

Vérifier ensuite [la liste des catégories](http://127.0.0.1:8000/api/categories/). Les identifiants dépendent de la base locale.

## Routes de l’API

Les chemins du tableau sont relatifs à l’URL de base de chaque environnement.

| Environnement | URL de base |
| --- | --- |
| Développement local | `http://127.0.0.1:8000/api/` |
| Production — alwaysdata | `https://joj-news.alwaysdata.net/sunu-idees/api/` |
| Production — proxy Netlify | `https://sunu-idees-1l5k.netlify.app/api/` |

| Méthode | Chemin | Accès et fonction |
| --- | --- | --- |
| POST | `auth/register/` | Public · création de compte |
| GET | `auth/csrf/` | Public · obtenir le jeton CSRF et son cookie |
| POST | `auth/login/` | E-mail, mot de passe et CSRF · ouvrir une session |
| POST | `auth/refresh/` | Cookie HttpOnly et CSRF · renouveler la session |
| POST | `auth/logout/` | CSRF · révoquer le jeton de renouvellement présent et supprimer son cookie |
| GET | `auth/profile/` | Membre · consulter son profil |
| GET | `categories/` | Public · catégories actives |
| GET | `idees/` | Public · mur des idées |
| POST | `idees/` | Membre · publier une idée |
| GET | `idees/{id}/` | Public · consulter une idée |
| PUT, PATCH, DELETE | `idees/{id}/` | Auteur · modifier ou supprimer une idée active |
| POST, DELETE | `idees/{id}/like/` | Membre · ajouter ou retirer un « J’aime » |
| GET | `mes-idees/` | Membre · retrouver ses publications |

### Authentification

L’inscription attend `first_name`, `last_name`, `email`, `password` et `confirm_password`. Pour tester ensuite la connexion avec un navigateur ou Postman, conserver les cookies entre les requêtes.

1. **Préparer le CSRF.** Envoyer `GET /api/auth/csrf/`. Conserver le cookie `csrftoken` et lire `csrfToken` dans le JSON. Transmettre cette valeur dans l’en-tête `X-CSRFToken` du prochain POST protégé.
2. **Se connecter.** Envoyer `POST /api/auth/login/` avec `email` et `password`. Le JSON contient uniquement `access`. Django place le jeton de renouvellement dans le cookie HttpOnly `sunu_refresh`, limité au chemin `/api/auth/`. La connexion renouvelle également le secret CSRF.
3. **Consulter le profil.** Envoyer `GET /api/auth/profile/` avec l’en-tête `Authorization: Bearer <access>`. Le jeton d’accès dure 15 minutes.
4. **Renouveler la session.** Refaire l’étape 1 puis envoyer `POST /api/auth/refresh/` sans corps. Le navigateur transmet le cookie automatiquement si les requêtes incluent les cookies. Django renvoie un nouvel `access`, révoque le jeton de renouvellement utilisé et remplace le cookie. Chaque nouveau jeton de renouvellement est valable sept jours.
5. **Se déconnecter.** Refaire l’étape 1 puis envoyer `POST /api/auth/logout/` sans corps. Django révoque le jeton de renouvellement valide et demande la suppression du cookie. Le client efface le profil et le jeton d’accès après confirmation. Un jeton d’accès déjà émis peut rester valide jusqu’à son expiration.

Les vues [LoginView, RefreshView et LogoutView](users/views.py) définissent ces échanges. Un renouvellement sans cookie valide renvoie `401`. Une requête protégée sans jeton CSRF valide renvoie `403`.

### Publier une idée

Exemple de corps JSON pour `POST /api/idees/` avec classification automatique.

```json
{
  "titre": "Organiser une journée sportive",
  "description": "Organiser un tournoi entre les différentes promotions."
}
```

Pour choisir la catégorie, ajouter `categorie_id` avec un identifiant actif obtenu via `GET /api/categories/`. Une catégorie invalide entraîne une réponse HTTP 400. Modifier le titre avec PATCH conserve la catégorie existante si aucune nouvelle catégorie n’est fournie.

### Classification et confidentialité

Le choix manuel évite l’appel à OpenRouter. À la création, si le champ `categorie_id` est absent et qu’une clé est configurée, le backend envoie le titre, la description et les catégories actives à OpenRouter. Éviter les informations personnelles dans les contributions.

1. Le backend interroge le modèle principal et vérifie que sa réponse correspond à une catégorie active.
2. En cas d’échec ou de réponse invalide, il essaie le modèle de secours si celui-ci est configuré.
3. Si les deux essais échouent ou si la clé est absente, il cherche la catégorie active « Amélioration technique ».
4. Si aucune catégorie ne peut être attribuée, l’API renvoie HTTP 400 et invite à sélectionner une catégorie.

Le classement peut être imprécis, notamment lorsque la catégorie de secours est utilisée.

### Filtres et pagination

- `GET /api/idees/?page=2` renvoie la deuxième page du mur actif.
- `GET /api/idees/?categorie=1&archivee=false` filtre les idées actives de la catégorie 1, si elle existe.
- `GET /api/idees/?archivee=true` affiche les archives.
- `GET /api/mes-idees/` inclut les deux statuts par défaut. Ajouter `?archivee=false` pour ses seules idées actives.

Les listes paginées renvoient `count`, `next`, `previous` et `results`. Chaque carte fournit notamment `nombre_likes`, `est_auteur` et `a_like`.

## Connexion avec Angular

Ouvrir le frontend sur `http://127.0.0.1:4200` et appeler `http://127.0.0.1:8000/api/`. En développement, Django fait confiance à cette origine pour la protection CSRF. Utiliser le même hôte pour les deux serveurs et activer `withCredentials: true` sur les requêtes CSRF, de connexion, de renouvellement et de déconnexion.


## Déploiement en production

### Infrastructure

| Composant | Configuration |
| --- | --- |
| Hébergement backend | alwaysdata |
| Serveur d’application | Python WSGI |
| Version de Python | 3.14 |
| Base de données | PostgreSQL 17 |
| Hébergement frontend | Netlify |
| Communication frontend/backend | Reverse proxy Netlify |
| Classification automatique | OpenRouter |
| Protocole | HTTPS |

### Configuration de production

Le backend utilise des variables d’environnement pour distinguer la configuration locale de celle de production.

| Variable | Rôle |
| --- | --- |
| `DEBUG` | Désactiver le mode débogage en production avec `False` |
| `DJANGO_HOST` | Définir l’hôte autorisé par Django |
| `SUNU_ORIGIN` | Définir l’origine du frontend autorisée pour les requêtes CSRF |
| `SECRET_KEY` | Fournir la clé secrète de Django |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Configurer la connexion PostgreSQL |
| `OPENROUTER_API_KEY` | Authentifier les appels à OpenRouter |

Les informations sensibles sont conservées dans un fichier `.env` exclu du dépôt Git.

### Communication avec le frontend

Le frontend Angular utilise des chemins relatifs commençant par `/api/`.

Netlify transmet ces requêtes au backend Django hébergé sur alwaysdata grâce à un reverse proxy.

Cette architecture permet au navigateur de communiquer avec l’API depuis la même origine que le frontend et de conserver le fonctionnement des cookies HttpOnly et de la protection CSRF.

Le préfixe `/sunu-idees` est pris en compte par Django et Swagger grâce à la configuration `FORCE_SCRIPT_NAME`.

### Sécurité en production

- Désactivation du mode débogage.
- Redirection des requêtes HTTP vers HTTPS.
- Restriction des hôtes et des origines autorisées.
- Protection CSRF des opérations sensibles d’authentification.
- Stockage du jeton de renouvellement dans un cookie HttpOnly et Secure.
- Rotation et révocation des jetons de renouvellement.
- Utilisation de noms de cookies spécifiques à Sunu-Idées pour éviter les conflits avec les autres applications hébergées sur le même domaine.

## Documentation interactive de l'API

La documentation est générée automatiquement avec drf-spectacular.

### En production

- [Swagger UI](https://joj-news.alwaysdata.net/sunu-idees/api/docs/)
- [Redoc](https://joj-news.alwaysdata.net/sunu-idees/api/redoc/)
- [Schéma OpenAPI](https://joj-news.alwaysdata.net/sunu-idees/api/schema/)

### En développement local

- [Swagger UI](http://127.0.0.1:8000/api/docs/)
- [Redoc](http://127.0.0.1:8000/api/redoc/)
- [Schéma OpenAPI](http://127.0.0.1:8000/api/schema/)

Le bouton **Authorize** permet de fournir le jeton d’accès aux opérations protégées par JWT.

Pour tester les opérations qui utilisent les cookies et le CSRF, suivre la [procédure d’authentification](#authentification) dans le frontend ou Postman.

## Tests

Dans un terminal ouvert à la racine du backend avec l’environnement virtuel actif, exécuter la suite complète ou une seule application.

```powershell
python manage.py test users idees --keepdb -v 2
python manage.py test users --keepdb
python manage.py test idees --keepdb
```

La suite comprend **39 tests**. Les 19 tests de [users](users/tests.py) couvrent les comptes, le profil, les cookies HttpOnly, le CSRF et la révocation des jetons. Les 20 tests de [idees](idees/tests.py) couvrent le mur, les droits, l’archivage, les interactions et le classement. Les appels IA sont simulés.

Si PostgreSQL refuse de créer la base de test, vérifier que `test_sunu_idees_db` existe et appartient à `sunu_idees_user`, puis relancer avec `--keepdb`. Garder `DB_NAME=sunu_idees_db` dans le fichier de développement.

## Développeuse

**Dado Watt** · [GitHub](https://github.com/Dadowatt)
