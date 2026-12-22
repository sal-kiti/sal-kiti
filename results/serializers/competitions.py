from typing import Any

from django.conf import settings
from django.utils.translation import gettext_lazy as _
from dry_rest_permissions.generics import DRYPermissionsField
from rest_framework import serializers, status
from rest_framework.exceptions import NotAuthenticated, PermissionDenied

from results.mixins.eager_loading import EagerLoadingMixin
from results.models.competitions import (
    Competition,
    CompetitionLayout,
    CompetitionLevel,
    CompetitionResultType,
    CompetitionType,
)
from results.models.events import Event
from results.models.organizations import Organization
from results.serializers.events import EventLimitedSerializer
from results.serializers.organizations import OrganizationSerializer
from results.utils.custom_validation import CustomValidation
from results.utils.permissions import is_area_manager, is_organization_member, is_sport_manager


class CompetitionLevelSerializer(serializers.ModelSerializer[CompetitionLevel]):
    """
    Serializer for competition levels
    """

    permissions = DRYPermissionsField()

    class Meta:
        model = CompetitionLevel
        fields = (
            "id",
            "name",
            "abbreviation",
            "area_competition",
            "historical",
            "order",
            "requirements",
            "permissions",
        )


class CompetitionTypeSerializer(serializers.ModelSerializer[CompetitionType]):
    """
    Serializer for competition types
    """

    permissions = DRYPermissionsField()

    class Meta:
        model = CompetitionType
        fields = (
            "id",
            "name",
            "abbreviation",
            "number_of_rounds",
            "max_result",
            "min_result",
            "sport",
            "personal",
            "team",
            "layout",
            "requirements",
            "historical",
            "permissions",
        )


class CompetitionLayoutSerializer(serializers.ModelSerializer[CompetitionLayout]):
    """
    Serializer for competition layouts
    """

    permissions = DRYPermissionsField()

    class Meta:
        model = CompetitionLayout
        fields = ("id", "type", "label", "name", "block", "row", "col", "order", "hide", "show", "permissions")


class CompetitionResultTypeSerializer(serializers.ModelSerializer[CompetitionResultType]):
    """
    Serializer for competition result types
    """

    permissions = DRYPermissionsField()

    class Meta:
        model = CompetitionResultType
        fields = ("id", "competition_type", "name", "abbreviation", "max_result", "min_result", "type", "permissions")


class CompetitionResultTypeLimitedSerializer(serializers.ModelSerializer[CompetitionResultType]):
    """
    Limited serializer for competition result types
    """

    class Meta:
        model = CompetitionResultType
        fields = ("id", "name", "abbreviation", "type")


class CompetitionSerializer(serializers.ModelSerializer[Competition], EagerLoadingMixin):
    """
    Serializer for competitions
    """

    type_info = CompetitionTypeSerializer(read_only=True, source="type")
    type = serializers.PrimaryKeyRelatedField(queryset=CompetitionType.objects.all())
    level_info = CompetitionLevelSerializer(read_only=True, source="level")
    level = serializers.PrimaryKeyRelatedField(queryset=CompetitionLevel.objects.all())
    organization_info = OrganizationSerializer(read_only=True, source="organization")
    organization = serializers.PrimaryKeyRelatedField(queryset=Organization.objects.all())
    event_info = EventLimitedSerializer(read_only=True, source="event")
    event = serializers.PrimaryKeyRelatedField(queryset=Event.objects.all())
    has_results = serializers.BooleanField(
        read_only=True,
        label=_("Has public results"),
    )

    permissions = DRYPermissionsField()

    _PREFETCH_RELATED_FIELDS = [
        "type",
        "level",
        "event",
        "event__organization__areas",
        "organization",
        "organization__areas",
    ]

    class Meta:
        model = Competition
        fields = (
            "id",
            "name",
            "description",
            "date_start",
            "date_end",
            "location",
            "organization",
            "organization_info",
            "event",
            "event_info",
            "type",
            "type_info",
            "level",
            "level_info",
            "layout",
            "locked",
            "public",
            "trial",
            "approved",
            "permissions",
            "has_results",
        )

    # Any: validated data maps each field name to a value of that field's type.
    def _check_dates(self, data: dict[str, Any]) -> None:
        """Raise ValidationError if the competition dates are in the wrong order or outside the event's dates."""
        if "date_end" in data and "date_start" in data and data["date_end"] < data["date_start"]:
            raise serializers.ValidationError(_("Start date may not be later than End date."))
        if "event" in data:
            event = data["event"]
        elif self.instance:
            event = self.instance.event
        else:
            event = None
        if event and "date_start" in data and data["date_start"] < event.date_start:
            raise serializers.ValidationError(_("Start date cannot be before event start date."))
        if event and "date_end" in data and data["date_end"] > event.date_end:
            raise serializers.ValidationError(_("End date cannot be later than event end date."))

    # Any: validated data maps each field name to a value of that field's type.
    def validate(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Checks permissions to create or modify competitions.

        Users may create and modify competitions organized by the clubs they
        represent, unless the competition is locked by the staff.
        """
        user = self.context["request"].user
        if not user.is_authenticated:
            raise NotAuthenticated(_("User not authenticated"))
        self._check_dates(data)
        if (
            user.is_superuser
            or user.is_staff
            or self.instance
            and is_sport_manager(self.instance.type.sport, user)
            or (
                (
                    not self.instance
                    or is_area_manager(self.instance.organization, user)
                    and self.instance.level.area_competition
                )
                and (
                    "organization" not in data
                    or is_area_manager(data["organization"], user)
                    and data["level"].area_competition
                )
            )
        ):
            return data
        if not (self.instance and is_organization_member(self.instance.organization, user)) and (
            "organization" not in data or not is_organization_member(data["organization"], user)
        ):
            raise PermissionDenied(_("No permission to alter or create an competition."))
        # A competition without an event isn't locked by an event.
        event = self.instance.event if self.instance else data.get("event")
        if (
            self.instance
            and self.instance.locked
            or (event is not None and event.locked)
            or ("locked" in data and data["locked"])
        ):
            raise PermissionDenied(_("No permission to alter or create a locked competition."))
        if settings.COMPETITION_PUBLISH_REQUIRES_STAFF and (
            (not self.instance or not self.instance.public) and "public" in data and data["public"]
        ):
            raise CustomValidation(_("No permission to publish competition."), "publish", status.HTTP_403_FORBIDDEN)
        if (not self.instance or not self.instance.approved) and "approved" in data and data["approved"]:
            raise CustomValidation(_("No permission to approve competition."), "approved", status.HTTP_403_FORBIDDEN)
        return data


class CompetitionLimitedSerializer(CompetitionSerializer):
    """
    Serializer for limited competition results
    """

    class Meta:
        model = Competition
        fields = (
            "id",
            "name",
            "date_start",
            "date_end",
            "type",
            "type_info",
            "level",
            "level_info",
            "locked",
            "public",
            "trial",
        )
