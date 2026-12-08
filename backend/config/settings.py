"""
Configuración Django para BuildCorp Evaluación N.º 4.

Lee variables sensibles desde `.env` (ver `.env.example`).
No almacena secretos literales en el código fuente.
"""
from datetime import timedelta
import os
from pathlib import Path

from django.core.management.utils import get_random_secret_key
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes", "si", "sí")


def env_list(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


DEBUG = env_bool("DJANGO_DEBUG", True)

_secret_from_env = os.environ.get("DJANGO_SECRET_KEY", "").strip()
if _secret_from_env:
    SECRET_KEY = _secret_from_env
elif DEBUG:
    SECRET_KEY = get_random_secret_key()
else:
    raise ValueError("DJANGO_SECRET_KEY es obligatorio cuando DJANGO_DEBUG=False.")

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Terceros
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt",
    "django_filters",
    "drf_spectacular",
    "storages",
    # Aplicación principal
    "api",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# ---------------------------------------------------------------------------
# Base de datos: Amazon RDS PostgreSQL (en local se permite DB_ENGINE=sqlite)
# ---------------------------------------------------------------------------
DB_ENGINE = os.environ.get("DB_ENGINE", "postgres").strip().lower()
if DB_ENGINE == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    def obtener_clave_bd() -> str:
        """Clave de PostgreSQL.

        En AWS: RDS genera la clave y la guarda en Secrets Manager (DB_SECRET_ARN).
        Django la lee al iniciar usando el rol IAM de la EC2, sin llaves ni clave en .env.
        En local: se usa DB_PASSWORD del .env.
        """
        secret_arn = os.environ.get("DB_SECRET_ARN", "").strip()
        if not secret_arn:
            return os.environ.get("DB_PASSWORD", "")
        import json

        import boto3

        region = secret_arn.split(":")[3]
        cliente = boto3.client("secretsmanager", region_name=region)
        secreto = cliente.get_secret_value(SecretId=secret_arn)
        return json.loads(secreto["SecretString"])["password"]

    db_host = os.environ.get("DB_HOST", "localhost")
    db_sslmode = os.environ.get("DB_SSLMODE", "").strip()
    pg_options = {}
    if db_sslmode:
        pg_options["sslmode"] = db_sslmode
    elif db_host not in ("localhost", "127.0.0.1"):
        pg_options["sslmode"] = "require"

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "buildcorp"),
            "USER": os.environ.get("DB_USER", "buildcorp_admin"),
            "PASSWORD": obtener_clave_bd(),
            "HOST": db_host,
            "PORT": os.environ.get("DB_PORT", "5432"),
            "CONN_MAX_AGE": 60,
            **({"OPTIONS": pg_options} if pg_options else {}),
        }
    }

# ---------------------------------------------------------------------------
# Criptografía y protección de contraseñas (Actividad 3)
# ---------------------------------------------------------------------------
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------------------
# Archivos estáticos y media: Amazon S3 (Actividad 6) o local en desarrollo
# ---------------------------------------------------------------------------
USE_S3 = env_bool("USE_S3", False)

if USE_S3:
    AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME", "")
    AWS_S3_REGION_NAME = os.environ.get("AWS_S3_REGION_NAME", "us-east-1")
    # En EC2 Backend usar IAM Instance Profile; solo leer llaves si están en .env local
    _aws_key = os.environ.get("AWS_ACCESS_KEY_ID", "").strip()
    _aws_secret = os.environ.get("AWS_SECRET_ACCESS_KEY", "").strip()
    if _aws_key and _aws_secret:
        AWS_ACCESS_KEY_ID = _aws_key
        AWS_SECRET_ACCESS_KEY = _aws_secret

    AWS_DEFAULT_ACL = None  # Obligatorio en buckets con ACLs deshabilitadas (BucketOwnerEnforced)
    AWS_QUERYSTRING_AUTH = True  # Acceso controlado vía URLs prefirmadas (Block Public Access ON)
    AWS_QUERYSTRING_EXPIRE = int(os.environ.get("AWS_S3_PRESIGNED_EXPIRE", 300))
    AWS_S3_FILE_OVERWRITE = False
    AWS_S3_OBJECT_PARAMETERS = {
        "ServerSideEncryption": "AES256",
    }

    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                "location": "media",
            },
        },
        "staticfiles": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                "location": "static",
            },
        },
    }
    STATIC_URL = f"https://{AWS_STORAGE_BUCKET_NAME}.s3.{AWS_S3_REGION_NAME}.amazonaws.com/static/"
    MEDIA_URL = f"https://{AWS_STORAGE_BUCKET_NAME}.s3.{AWS_S3_REGION_NAME}.amazonaws.com/media/"
else:
    STATIC_URL = "/static/"
    STATIC_ROOT = BASE_DIR / "staticfiles"
    MEDIA_URL = "/media/"
    MEDIA_ROOT = BASE_DIR / "media"
    STORAGES = {
        "default": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
        },
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    }

# ---------------------------------------------------------------------------
# Django REST Framework + SimpleJWT + OpenAPI
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=int(os.environ.get("JWT_ACCESS_MINUTES", 30))),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=int(os.environ.get("JWT_REFRESH_DAYS", 1))),
    "AUTH_HEADER_TYPES": ("Bearer",),
    "ROTATE_REFRESH_TOKENS": False,
}

SPECTACULAR_SETTINGS = {
    "TITLE": "BuildCorp API RESTful · Evaluación 4",
    "DESCRIPTION": "API RESTful protegida con JWT para gestión de activos, bodegas, contratistas y préstamos.",
    "VERSION": "1.0.0",
}

# ---------------------------------------------------------------------------
# CORS y encabezados de seguridad (para DAST / OWASP ZAP)
# ---------------------------------------------------------------------------
CORS_ALLOWED_ORIGINS = env_list(
    "CORS_ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)
CORS_ALLOW_ALL_ORIGINS = False

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
