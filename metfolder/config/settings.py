import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
E = os.environ.get

SECRET_KEY = E("SECRET_KEY", "dev-only-change-me")
DEBUG = E("DEBUG", "0") == "1"
ALLOWED_HOSTS = E("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "rest_framework", "rest_framework.authtoken",
    "apps.accounts", "apps.folders", "apps.airlines", "apps.forecasts", "apps.reports",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.accounts.middleware.ForcePasswordChangeMiddleware",
    "apps.airlines.middleware.DailyRequestMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"], "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "apps.accounts.context.org",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"

if E("DB_NAME"):
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql", "NAME": E("DB_NAME"), "USER": E("DB_USER", ""),
        "PASSWORD": E("DB_PASSWORD", ""), "HOST": E("DB_HOST", "127.0.0.1"), "PORT": E("DB_PORT", "5432"),
        "CONN_MAX_AGE": 60,
    }}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = ["apps.accounts.backends.EmailOrUsernameBackend"]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "apps.accounts.validators.ComplexPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]
PASSWORD_RESET_TIMEOUT = 300  # reset link works for 5 minutes
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Kathmandu"
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
METAR_URL = E("METAR_URL", "https://aviationweather.gov/api/data/metar?ids={icao}&format=raw")
TAF_URL = E("TAF_URL", "https://aviationweather.gov/api/data/taf?ids={icao}&format=raw")
WEATHER_CACHE_SECONDS = 120

if E("EMAIL_HOST"):
    EMAIL_HOST = E("EMAIL_HOST"); EMAIL_PORT = int(E("EMAIL_PORT", "587"))
    EMAIL_HOST_USER = E("EMAIL_HOST_USER", ""); EMAIL_HOST_PASSWORD = E("EMAIL_HOST_PASSWORD", "")
    EMAIL_USE_TLS = True
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = E("DEFAULT_FROM_EMAIL", "aviationmet.mfd@gmail.com")

# Printed header (edit here when AMS supplies the final NMD format)
ORG_HEADER = ["Government of Nepal", "Ministry of Energy, Water Resources and Irrigation",
              "Nepal Meteorological Department", "Meteorological Forecasting Division",
              "TIA Kathmandu, Nepal"]
ORG_FOOTER = "Gauchar, Tribhuvan International Airport · 01-4113345, 01-4113191 · aviationmet.mfd@gmail.com"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.TokenAuthentication",
                                       "rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination", "PAGE_SIZE": 50,
}
if not DEBUG:
    SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = E("HTTPS", "0") == "1"
