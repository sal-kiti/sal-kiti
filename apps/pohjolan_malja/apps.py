from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class PohjolanMaljaConfig(AppConfig):
    """SAL Pohjolan Malja, a club competition scored from SM competition results."""

    name = "apps.pohjolan_malja"
    label = "pohjolan_malja"
    verbose_name = _("Pohjolan Malja")
