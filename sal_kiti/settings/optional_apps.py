"""Resolve the optional, deployment-specific apps to install."""

from django.core.exceptions import ImproperlyConfigured

AVAILABLE_OPTIONAL_APPS: tuple[str, ...] = (
    "apps.divari",
    "apps.pohjolan_malja",
    "apps.sjal_ranking",
)


def resolve_optional_apps(configured: list[str] | tuple[str, ...], env_value: str | None = None) -> list[str]:
    """Return the optional apps to add to ``INSTALLED_APPS``.

    :param configured: ``KITI_OPTIONAL_APPS`` from the settings.
    :param env_value: comma-separated ``KITI_OPTIONAL_APPS`` environment variable. If set, it replaces
        ``configured``. An empty string disables all optional apps.
    :raises ImproperlyConfigured: if an app is not in ``AVAILABLE_OPTIONAL_APPS``.
    """
    if env_value is not None:
        configured = [app.strip() for app in env_value.split(",") if app.strip()]
    unknown = sorted(set(configured) - set(AVAILABLE_OPTIONAL_APPS))
    if unknown:
        raise ImproperlyConfigured(
            f"Unknown optional apps in KITI_OPTIONAL_APPS: {unknown}. Available: {list(AVAILABLE_OPTIONAL_APPS)}"
        )
    return list(dict.fromkeys(configured))
