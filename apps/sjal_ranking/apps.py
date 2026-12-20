from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class SjalRankingConfig(AppConfig):
    """SJAL archer ranking, calculated from core results."""

    name = "apps.sjal_ranking"
    label = "sjal_ranking"
    verbose_name = _("SJAL ranking")
