"""
Local settings file for SAL Kiti project.

For the full list of settings and their values, see
https://docs.djangoproject.com/en/2.2/ref/settings/
"""

import sys
from typing import Any

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "change_me"

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False

# Optional, deployment-specific apps. Available: "apps.divari" (SJAL divari team competition),
# "apps.pohjolan_malja" (SAL Pohjolan Malja club competition) and "apps.sjal_ranking" (SJAL archer ranking).
# The KITI_OPTIONAL_APPS environment variable (comma-separated) overrides this setting.
KITI_OPTIONAL_APPS: list[str] = []

# List of allowed hosts
ALLOWED_HOSTS = ["localhost"]
CSRF_TRUSTED_ORIGINS = ["http://localhost"]
CORS_ALLOWED_ORIGINS = ["http://localhost"]
CORS_ALLOW_CREDENTIALS = True

FAKER_LOCALE = "en_US"

# Write log as this user when running management commands
DEFAULT_LOG_USER_ID = 1

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": "mydb",
        "USER": "mydbuser",
        "PASSWORD": "mydbpassword",
        "OPTIONS": {
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
        },
    }
}

# If true, new record will be created for the same result as the previous record.
CREATE_RECORD_FOR_SAME_RESULT_VALUE = False

# Should publishing events and competitions require staff or superuser.
# If false, organizers may also publish events and competitions.
COMPETITION_PUBLISH_REQUIRES_STAFF = True
EVENT_PUBLISH_REQUIRES_STAFF = True

# Set to True to change approval status of all event's competitions with the event.
APPROVE_COMPETITIONS_WITH_EVENT = False
REMOVE_COMPETITION_APPROVAL_WITH_EVENT = False

# Check competition type and level requirements when importing results.
# Turn False to ignore requirements check during import.
# CHECK_COMPETITION_REQUIREMENTS = True

# Automatically publish results when they are created. Default is True.
# AUTO_PUBLISH_RESULTS = True

# Gender and date of birth are available through API to these users
UNMASKED_ATHLETE_USERS = ["admin"]

# Gender options in result filtering. This allows users to find out gender or athletes so it's empty (disabled) by
# default.
# GENDER_IN_RESULT_LIST_FILTERING = ["M", "W"]

# Limit visiblity of non public events and competitions, possible values: authenticated / staff / None (no limits)
LIMIT_NON_PUBLIC_EVENT_AND_COMPETITION = "authenticated"

# memcached is recommended for production use
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        # 'BACKEND': 'django.core.cache.backends.memcached.MemcachedCache',
        # 'LOCATION': '127.0.0.1:11211',
    }
}

# Automatically create auth tokens for created users
CREATE_AUTH_TOKENS = True

CACHE_MIDDLEWARE_ALIAS = "default"
CACHE_MIDDLEWARE_SECONDS = 60 * 5
CACHE_MIDDLEWARE_KEY_PREFIX = ""

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
DEFAULT_FROM_EMAIL = "no-reply@example.org"

# List of email addresses to notify when new competition or event is created
COMPETITION_CREATION_NOTIFICATION_ADDRESSES = ["creation@example.org", "competition@example.org"]
EVENT_CREATION_NOTIFICATION_ADDRESSES = ["creation@example.org", "event@example.org"]
# Send new competition notifications also to sport managers' personal addresses.
COMPETITION_CREATION_NOTIFY_SPORT_MANAGERS = False
# Send new competition notifications also if event is unapproved. By default, notifications are sent only for approved
# events.
COMPETITION_CREATION_NOTIFICATION_IF_EVENT_UNAPPROVED = False

# Should athlete information to be limited to active information for different user types.
# If information has start or end time, it is checked when True.
LIMIT_ATHLETE_INFORMATION_TO_ACTIVE_UNAUTHENTICATED = True
LIMIT_ATHLETE_INFORMATION_TO_ACTIVE_USER = True
LIMIT_ATHLETE_INFORMATION_TO_ACTIVE_STAFF = False
LIMIT_ATHLETE_INFORMATION_TO_ACTIVE_SUPERUSER = False

STATIC_ROOT = "/path/to/static/"

LOCALE_PATHS = ["/path/to/sal-sal_kiti/locale", "/path/to/sal-sal_kiti/results/locale"]

SUOMISPORT: dict[str, Any] = {
    "BASE_URL": "https://www.suomisport.fi/api/public/v2/",
    "CLIENT_ID": "",
    "CLIENT_SECRET": "",
    "ORGANIZATION_ID": "",
    "TOKEN_URL": "https://www.suomisport.fi/oauth2/token",
    "LICENCE_TYPES": ["Competition"],
    "FETCH_SIZE": 1000,
}

if "test" in sys.argv:
    DATABASES["default"] = {"ENGINE": "django.db.backends.sqlite3"}
