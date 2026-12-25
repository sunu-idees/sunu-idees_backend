import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Charger les variables d'environnement depuis le fichier .env.
load_dotenv(BASE_DIR / '.env')

# Récupérer la clé secrète depuis l'environnement pour éviter
# son exposition dans le code source.
SECRET_KEY = os.environ['SECRET_KEY']

# Désactiver le mode débogage par défaut si la variable est absente.
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

# Autoriser les hôtes selon l'environnement.
if DEBUG:
    ALLOWED_HOSTS = ['127.0.0.1', 'localhost', '[::1]']
else:
    ALLOWED_HOSTS = [os.environ['DJANGO_HOST']]


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Applications tierces
    'rest_framework',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'drf_spectacular',

    # Applications locales
    'users',
    'idees',
]

# Utilisation du modèle utilisateur personnalisé pour l'authentification par email
AUTH_USER_MODEL = 'users.User'

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


#Database
# Configurer la connexion à PostgreSQL à partir des variables d'environnement.
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ['DB_NAME'],
        'USER': os.environ['DB_USER'],
        'PASSWORD': os.environ['DB_PASSWORD'],
        'HOST': os.environ['DB_HOST'],
        'PORT': os.environ['DB_PORT'],
    }
}


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = 'fr'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration

# Afficher les e-mails dans le terminal uniquement en développement.
if DEBUG:
    MAILERS = {
        'default': {
            'BACKEND': 'django.core.mail.backends.console.EmailBackend',
        },
    }

# Utiliser JWT comme mécanisme d'authentification par défaut de l'API REST.
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

# Définir la durée de validité des jetons et leur renouvellement sécurisé.
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),

    # Générer un nouveau refresh token à chaque renouvellement.
    'ROTATE_REFRESH_TOKENS': True,

    # Révoquer l'ancien refresh token pour empêcher sa réutilisation.
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# Configuration du cookie contenant le refresh token JWT.
JWT_REFRESH_COOKIE = {
    'key': 'sunu_refresh',
    'httponly': True,
    'secure': not DEBUG,
    'samesite': 'Lax',
    'path': '/api/auth/',
    'max_age': int(
        SIMPLE_JWT['REFRESH_TOKEN_LIFETIME'].total_seconds()
    ),
}

# Configuration du service de classification automatique des idées.
OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY')
OPENROUTER_MODEL = os.getenv('OPENROUTER_MODEL', 'openrouter/free')
OPENROUTER_URL = os.getenv(
    'OPENROUTER_URL',
    'https://openrouter.ai/api/v1/chat/completions'
)

# Modèle de secours en cas d'échec du modèle principal
OPENROUTER_FALLBACK_MODEL = os.getenv("OPENROUTER_FALLBACK_MODEL")

# Autoriser Angular à communiquer avec Django en local.
CORS_ALLOWED_ORIGINS = [
    'http://127.0.0.1:4200',
    'http://localhost:4200',
] if DEBUG else []

CORS_ALLOW_CREDENTIALS = DEBUG

# Définir les origines de confiance pour la protection CSRF.
CSRF_TRUSTED_ORIGINS = (
    CORS_ALLOWED_ORIGINS if DEBUG else [os.environ['SUNU_ORIGIN']]
)

# Exiger HTTPS pour les cookies en production.
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG

if not DEBUG:
    # Éviter les conflits de cookies avec JOJ News.
    CSRF_COOKIE_NAME = 'sunu_csrftoken'
    SESSION_COOKIE_NAME = 'sunu_sessionid'

    # Reconnaître les connexions HTTPS derrière le proxy alwaysdata.
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = True

# Configuration de la documentation OpenAPI
SPECTACULAR_SETTINGS = {
    'TITLE': 'Sunu-Idées API',
    'DESCRIPTION': (
        "API REST de gestion d'une boîte à idées collaborative "
        "avec authentification JWT, anonymat et classification "
        "automatique par intelligence artificielle."
    ),
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'CONTACT': {
        'name': 'Dado Watt',
        'url': 'https://github.com/Dadowatt',
    },
}

# Configurer le préfixe public du backend sur alwaysdata.
if not DEBUG:
    FORCE_SCRIPT_NAME = '/sunu-idees'

    # Conserver le préfixe dans les endpoints de Swagger.
    SPECTACULAR_SETTINGS['SCHEMA_PATH_PREFIX_INSERT'] = FORCE_SCRIPT_NAME