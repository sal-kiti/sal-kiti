from django.contrib.auth.models import AnonymousUser, Group, User
from django.db import models
from django.db.models import Q, QuerySet
from django.utils.translation import gettext_lazy as _
from dry_rest_permissions.generics import allow_staff_or_superuser
from rest_framework.request import Request

from results.mixins.change_log import LogChangesMixing


class Area(LogChangesMixing, models.Model):
    """Stores a single organizational area.

    Related to
     - :class:`django:django.contrib.auth.models.Group`
    """

    name = models.CharField(max_length=100, unique=True, verbose_name=_("Name"))
    abbreviation = models.CharField(max_length=100, unique=True, verbose_name=_("Abbreviation"))
    manager = models.OneToOneField(Group, on_delete=models.SET_NULL, blank=True, null=True, verbose_name=_("Manager"))

    def __str__(self) -> str:
        return self.abbreviation

    class Meta:
        ordering = ["name"]
        verbose_name = _("Area")
        verbose_name_plural = _("Areas")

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


class OrganizationManager(models.Manager["Organization"]):
    def get_user_organizations(self, user: User | AnonymousUser) -> QuerySet["Organization"]:
        """Get list of organizations which user has access either directly or through Area

        :param user: user object
        :return: queryset
        """
        groups = user.groups.all()
        return self.filter(Q(group__in=groups) | Q(areas__manager__in=groups))


class Organization(LogChangesMixing, models.Model):
    """Stores a single organization.

    Related to
     - :class:`django:django.contrib.auth.models.Group`
     - :class:`.organization.Area`
    """

    name = models.CharField(max_length=100, unique=True, verbose_name=_("Name"))
    abbreviation = models.CharField(max_length=100, verbose_name=_("Abbreviation"))
    external = models.BooleanField(default=False, verbose_name=_("External"))
    areas = models.ManyToManyField(Area, blank=True, verbose_name=_("Areas"))
    group = models.OneToOneField(Group, on_delete=models.SET_NULL, blank=True, null=True, verbose_name=_("Group"))
    sport_id = models.CharField(max_length=15, unique=True, null=True, blank=True, verbose_name=_("Sport ID"))
    historical = models.BooleanField(default=False, verbose_name=_("Historical"))

    objects = OrganizationManager()

    def __str__(self) -> str:
        return f"{self.abbreviation} - {self.name}"

    class Meta:
        ordering = ["name"]
        verbose_name = _("Organization")
        verbose_name_plural = _("Organizations")
        unique_together = ("name", "abbreviation")

    def is_manager(self, user: User | AnonymousUser) -> bool:
        """Check if user is organization manager either directly or through Area

        :param user: user object
        :return: bool
        """
        groups = user.groups.all()
        try:
            Organization.objects.filter(Q(group__in=groups) | Q(areas__manager__in=groups)).distinct().get(pk=self.pk)
            return True
        except Organization.DoesNotExist:
            pass
        return False

    def is_area_manager(self, user: User | AnonymousUser) -> bool:
        """Check if user has is area manager for the organization

        :param user: user object
        :return: bool
        """
        groups = user.groups.all()
        try:
            Organization.objects.filter(areas__manager__in=groups).distinct().get(pk=self.pk)
            return True
        except Organization.DoesNotExist:
            pass
        return False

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
