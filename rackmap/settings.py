"""Django settings for Rackmap.

Every value that could vary between machines is read from the environment with a
safe development default so a fresh clone boots with no .env file at all.
"""
import os
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent.parent

# --- Secrets: env first, clearly-labelled dev fallback so the app always boots.
SECRET_KEY = os.environ.get("SECRET_KEY", "cenius-dev-6f1c9ab4d27e3508")

DEBUG = os.environ.get("DEBUG", "true").lower() in {"1", "true", "yes", "on"}

ALLOWED_HOSTS = [h for h in os.environ.get("ALLOWED_HOSTS", "*").split(",") if h] or ["*"]


def _database_from_url(url: str) -> dict | None:
    """Translate a sqlite:// DATABASE_URL into Django's DATABASES entry.

    Only the embedded SQLite form is supported: Rackmap ships no database
    server dependency. Other schemes fall back to the bundled SQLite file.
    """
    parsed = urlparse(url)
    if parsed.scheme not in {"sqlite", "sqlite3"}:
        return None
    path = unquote(parsed.path)
    if parsed.netloc and parsed.netloc not in {"", "localhost"}:
        path = f"//{parsed.netloc}{path}"
    if not path or path == "/":
        path = "./db.sqlite3"
    return {"ENGINE": "django.db.backends.sqlite3", "NAME": path}


DATABASES = {
    "default": _database_from_url(os.environ.get("DATABASE_URL", ""))
    or {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("RACKMAP_DB_PATH", str(BASE_DIR / "db.sqlite3")),
        "OPTIONS": {"timeout": 20},
    }
}

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "inventory.apps.InventoryConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "rackmap.middleware.SecurityHeadersMiddleware",
]

ROOT_URLCONF = "rackmap.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "inventory.context_processors.nav_counts",
            ],
        },
    },
]

WSGI_APPLICATION = "rackmap.wsgi.application"
ASGI_APPLICATION = "rackmap.asgi.application"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 6}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Authentication routing -------------------------------------------------
LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/login/"

# Sessions survive the plain-HTTP preview: never set the Secure flags here.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14

# In-process cache is enough: single SQLite-backed instance, no Redis.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "rackmap-locmem",
    }
}

MESSAGE_STORAGE = "django.contrib.messages.storage.cookie.CookieStorage"

# Simple non-enumerating throttle for the login form.
LOGIN_MAX_ATTEMPTS = int(os.environ.get("LOGIN_MAX_ATTEMPTS", "15"))
LOGIN_ATTEMPT_WINDOW = int(os.environ.get("LOGIN_ATTEMPT_WINDOW", "300"))

DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
