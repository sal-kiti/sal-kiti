from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class DivariConfig(AppConfig):
    """SJAL divari, a team competition for archery clubs."""

    name = "apps.divari"
    # Existing SJAL databases have tables, migrations and permissions under this label.
    label = "divari"
    verbose_name = _("Divari")

    def ready(self) -> None:
        """Connect the signal handlers."""
        import apps.divari.signals  # noqa: F401
