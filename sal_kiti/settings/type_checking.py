"""Settings for mypy: the normal settings with every optional app installed, so their models are type checked."""

from sal_kiti.settings.optional_apps import AVAILABLE_OPTIONAL_APPS
from sal_kiti.settings.settings import *

KITI_OPTIONAL_APPS = list(AVAILABLE_OPTIONAL_APPS)
INSTALLED_APPS = [*(app for app in INSTALLED_APPS if app not in AVAILABLE_OPTIONAL_APPS), *KITI_OPTIONAL_APPS]
