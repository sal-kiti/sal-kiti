from django.contrib.auth.models import AnonymousUser, User
from django.db import models
from django.utils.translation import gettext_lazy as _
from dry_rest_permissions.generics import allow_staff_or_superuser, authenticated_users
from rest_framework.request import Request

from results.models.organizations import Organization

BOW_TYPE_CHOICES = (
    ("recurve", _("Recurve")),
    ("compound", _("Compound")),
    ("barebow", _("Barebow")),
    ("longbow", _("Longbow")),
    ("junrecurve", _("Junior Recurve")),
    ("juncompound", _("Junior Compound")),
    ("junbarebow", _("Junior Barebow")),
)
JUNIOR_BOW_TYPES = frozenset({"junrecurve", "juncompound", "junbarebow"})


def can_manage_organization(user: User | AnonymousUser, organization: Organization) -> bool:
    """Return True if the user is staff, a superuser or a member of the organization's group.

    The serializers use the same rule when creating competitions and results.
    """
    if user.is_staff or user.is_superuser:
        return True
    return organization.group_id is not None and user.groups.filter(pk=organization.group_id).exists()


class Competition(models.Model):
    """Stores a single competition."""

    organization = models.ForeignKey(Organization, related_name="divari_competition", on_delete=models.CASCADE)
    date = models.DateField(_("Date"))

    def __str__(self) -> str:
        return f"{self.organization}, {self.date}"

    class Meta:
        verbose_name = _("Competition")
        verbose_name_plural = _("Competitions")

    @staticmethod
    def has_read_permission(request: Request) -> bool:
        return True

    def has_object_read_permission(self, request: Request) -> bool:
        return True

    @staticmethod
    @authenticated_users
    def has_write_permission(request: Request) -> bool:
        return True

    @authenticated_users
    def has_object_write_permission(self, request: Request) -> bool:
        return can_manage_organization(request.user, self.organization)

    @authenticated_users
    def has_object_update_permission(self, request: Request) -> bool:
        return False

    @staticmethod
    @authenticated_users
    def has_create_permission(request: Request) -> bool:
        return True


class Season(models.Model):
    """Stores a single season."""

    name = models.CharField(_("Season name"), max_length=40)
    date_start = models.DateField(_("Start date"))
    date_end = models.DateField(_("End date"))
    result_count = models.SmallIntegerField(_("Number of included results"), default=1)
    start_level_recurve = models.SmallIntegerField(_("Recurve start level"), default=1)
    start_level_compound = models.SmallIntegerField(_("Compound start level"), default=1)
    start_level_barebow = models.SmallIntegerField(_("Barebow start level"), default=1)
    start_level_longbow = models.SmallIntegerField(_("Longbow start level"), default=1)
    start_level_junrecurve = models.SmallIntegerField(_("Junior Recurve start level"), default=1)
    start_level_juncompound = models.SmallIntegerField(_("Junior Compound start level"), default=1)
    start_level_junbarebow = models.SmallIntegerField(_("Junior Barebow start level"), default=1)

    def __str__(self) -> str:
        return f"{self.name}, {self.date_start} - {self.date_end}"

    class Meta:
        verbose_name = _("Season")
        verbose_name_plural = _("Seasons")

    @staticmethod
    def has_read_permission(request: Request) -> bool:
        return True

    def has_object_read_permission(self, request: Request) -> bool:
        return True

    @staticmethod
    @allow_staff_or_superuser
    def has_write_permission(request: Request) -> bool:
        return False

    @allow_staff_or_superuser
    def has_object_write_permission(self, request: Request) -> bool:
        return False

    @allow_staff_or_superuser
    def has_object_update_permission(self, request: Request) -> bool:
        return False

    @staticmethod
    @allow_staff_or_superuser
    def has_create_permission(request: Request) -> bool:
        return False


class Team(models.Model):
    """Stores a single team."""

    bow_type = models.CharField(_("Bow type"), max_length=11, choices=BOW_TYPE_CHOICES, default="recurve")
    organization = models.ForeignKey(Organization, related_name="divari_team", on_delete=models.CASCADE)
    number = models.SmallIntegerField(_("Number"))
    division = models.SmallIntegerField(_("Division"))
    season = models.ForeignKey(Season, on_delete=models.CASCADE)

    def __str__(self) -> str:
        return f"{self.season}: {self.organization} {self.bow_type} {self.number}"

    class Meta:
        verbose_name = _("Team")
        verbose_name_plural = _("Teams")

    @staticmethod
    def has_read_permission(request: Request) -> bool:
        return True

    def has_object_read_permission(self, request: Request) -> bool:
        return True

    @staticmethod
    @allow_staff_or_superuser
    def has_write_permission(request: Request) -> bool:
        return False

    @allow_staff_or_superuser
    def has_object_write_permission(self, request: Request) -> bool:
        return False

    @allow_staff_or_superuser
    def has_object_update_permission(self, request: Request) -> bool:
        return False

    @staticmethod
    @allow_staff_or_superuser
    def has_create_permission(request: Request) -> bool:
        return False


class TeamResult(models.Model):
    """Stores a single team result."""

    competition = models.ForeignKey(Competition, on_delete=models.CASCADE)
    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    result = models.SmallIntegerField(_("Result"))

    def __str__(self) -> str:
        return f"{self.competition}, {self.team}"

    class Meta:
        verbose_name = _("Team result")
        verbose_name_plural = _("Team results")


class SeasonResult(models.Model):
    """Stores a single season result."""

    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    result = models.SmallIntegerField(_("result"))

    def __str__(self) -> str:
        return f"{self.team}"

    class Meta:
        verbose_name = _("Season result")
        verbose_name_plural = _("Season results")
        ordering = ["team__bow_type", "team__division", "-result"]

    @staticmethod
    def has_read_permission(request: Request) -> bool:
        return True

    def has_object_read_permission(self, request: Request) -> bool:
        return True

    @staticmethod
    @allow_staff_or_superuser
    def has_write_permission(request: Request) -> bool:
        return False

    @allow_staff_or_superuser
    def has_object_write_permission(self, request: Request) -> bool:
        return False

    @allow_staff_or_superuser
    def has_object_update_permission(self, request: Request) -> bool:
        return False

    @staticmethod
    @allow_staff_or_superuser
    def has_create_permission(request: Request) -> bool:
        return False


class Result(models.Model):
    """Stores a single result."""

    competition = models.ForeignKey(Competition, on_delete=models.CASCADE)
    bow_type = models.CharField(_("Bow type"), max_length=11, choices=BOW_TYPE_CHOICES, default="recurve")
    TARGET_CHOICES = (("40", "40 cm"), ("60", "60 cm"), ("80", "80 cm"), ("122", "122 cm"))
    target_type = models.CharField(_("Target type"), max_length=3, choices=TARGET_CHOICES, default="40")
    athlete = models.CharField(_("Athlete"), max_length=50)
    result = models.SmallIntegerField(_("result"))

    def __str__(self) -> str:
        return f"{self.competition}, {self.athlete}"

    class Meta:
        verbose_name = _("Result")
        verbose_name_plural = _("Results")

    @staticmethod
    def has_read_permission(request: Request) -> bool:
        return True

    def has_object_read_permission(self, request: Request) -> bool:
        return True

    @staticmethod
    @authenticated_users
    def has_write_permission(request: Request) -> bool:
        return True

    @authenticated_users
    def has_object_write_permission(self, request: Request) -> bool:
        return can_manage_organization(request.user, self.competition.organization)

    @authenticated_users
    def has_object_update_permission(self, request: Request) -> bool:
        return can_manage_organization(request.user, self.competition.organization)

    @staticmethod
    @authenticated_users
    def has_create_permission(request: Request) -> bool:
        return True
