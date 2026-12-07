"""Django configuration for EKTHETO intelligence and administration."""

import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse, urlunparse

BASE_DIR = Path(__file__).resolve().parents[2]
DEBUG = os.getenv("DJANGO_DEBUG", "true" if os.getenv("ENVIRONMENT", "development") != "production" else "false").lower() == "true"
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
if not SECRET_KEY and not DEBUG:
    raise RuntimeError("DJANGO_SECRET_KEY must be configured in production")
if not SECRET_KEY:
    SECRET_KEY = "local-only-insecure-ektheto-django-key"

ALLOWED_HOSTS = [host.strip() for host in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",") if host.strip()]
if os.getenv("RENDER_EXTERNAL_HOSTNAME"):
    ALLOWED_HOSTS.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])
CSRF_TRUSTED_ORIGINS = [item.strip() for item in os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",") if item.strip()]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "backend.intelligence.apps.IntelligenceConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "backend.django_project.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "backend.django_project.wsgi.application"


def _database_config():
    url = os.getenv("DATABASE_URL", "sqlite:///./ektheto.db")
    parsed = urlparse(url)
    if parsed.scheme.startswith("sqlite"):
        path = unquote(parsed.path)
        if path in {"", "/:memory:"}:
            name = ":memory:"
        elif url.startswith("sqlite:////"):
            name = unquote(path)
        else:
            name = str((BASE_DIR / path.lstrip("/")).resolve()) if not Path(path).is_absolute() else path
        if os.getenv("RENDER_EXTERNAL_HOSTNAME") and name != ":memory:":
            # Render's application directory is read-only; keep SQLite in the
            # writable temporary filesystem when no managed PostgreSQL is set.
            name = os.path.join(os.getenv("RENDER_SQLITE_DIR", "/tmp/ektheto"), "ektheto.db")
            Path(name).parent.mkdir(parents=True, exist_ok=True)
        return {"ENGINE": "django.db.backends.sqlite3", "NAME": name}
    if parsed.scheme not in {"postgres", "postgresql", "postgresql+psycopg"}:
        raise RuntimeError("DATABASE_URL must use SQLite or PostgreSQL")
    query = parse_qs(parsed.query)
    options = {"sslmode": query.get("sslmode", ["prefer"])[0]}
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parsed.path.lstrip("/")),
        "USER": unquote(parsed.username or ""),
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": parsed.hostname or "",
        "PORT": parsed.port or "",
        "OPTIONS": options,
        "CONN_MAX_AGE": 60,
    }


def sqlalchemy_database_url():
    url = os.getenv("DATABASE_URL", "sqlite:///./ektheto.db")
    if os.getenv("RENDER_EXTERNAL_HOSTNAME") and url.startswith("sqlite"):
        sqlite_dir = os.getenv("RENDER_SQLITE_DIR", "/tmp/ektheto")
        Path(sqlite_dir).mkdir(parents=True, exist_ok=True)
        if Path(sqlite_dir).is_absolute():
            return "sqlite:////" + sqlite_dir.strip("/") + "/ektheto.db"
        return f"sqlite:///{Path(sqlite_dir, 'ektheto.db').resolve().as_posix()}"
    parsed = urlparse(url)
    if parsed.scheme == "postgresql+psycopg":
        return url
    if parsed.scheme in {"postgres", "postgresql"}:
        return urlunparse(parsed._replace(scheme="postgresql+psycopg"))
    return url


DATABASES = {"default": _database_config()}
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "pt-pt"
TIME_ZONE = "Africa/Luanda"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
DATA_ENCRYPTION_KEY = os.getenv("DATA_ENCRYPTION_KEY", "")
API_KEY_SALT = os.getenv("API_KEY_SALT", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
