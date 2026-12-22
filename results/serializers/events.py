from typing import Any

from django.conf import settings
from django.contrib.auth.models import AnonymousUser, User
from django.utils.translation import gettext_lazy as _
from dry_rest_permissions.generics import DRYPermissionsField
from rest_framework import serializers, status
from rest_framework.exceptions import NotAuthenticated, PermissionDenied

from results.mixins.eager_loading import EagerLoadingMixin
from results.models.competitions import Competition, CompetitionLevel, CompetitionType
from results.models.events import Event, EventContact
from results.models.organizations import Organization
from results.models.sports import Sport
from results.serializers.athletes import AthleteLimitedSerializer
from results.serializers.organizations import OrganizationSerializer
from results.utils.custom_validation import CustomValidation
from results.utils.permissions import (
    is_area_manager,
    is_organization_manager,
    is_organization_member,
    is_sport_manager,
)


class CompetitionInfoSerializer(serializers.ModelSerializer[Competition]):
    """
    Serializer for competition info in events
    """

    type = serializers.SlugRelatedField[CompetitionType](read_only=True, slug_field="name")
    level = serializers.SlugRelatedField[CompetitionLevel](read_only=True, slug_field="name")
    sport = serializers.PrimaryKeyRelatedField[Sport](read_only=True, source="type.sport")

    class Meta:
        model = Competition
        fields = ("id", "date_start", "date_end", "type", "sport", "level", "approved", "public")


class EventSerializer(serializers.ModelSerializer[Event], EagerLoadingMixin):
    """
    Serializer for events
    """

    organization_info = OrganizationSerializer(read_only=True, source="organization")
    organization = serializers.PrimaryKeyRelatedField(queryset=Organization.objects.all())
    competitions = CompetitionInfoSerializer(many=True, read_only=True)
    permissions = DRYPermissionsField()
    has_results = serializers.BooleanField(
        read_only=True,
        label=_("Has public results"),
    )

    _PREFETCH_RELATED_FIELDS = [
        "organization",
        "organization__areas",
        "competitions",
        "competitions__level",
        "competitions__type",
        "competitions__type__sport",
    ]

    class Meta:
        model = Event
        # Variable length: EventPatchSchemaSerializer adds a field.
        fields: tuple[str, ...] = (
            "id",
            "name",
            "description",
            "date_start",
            "date_end",
            "location",
            "organization",
            "organization_info",
            "public",
            "competitions",
            "locked",
            "approved",
            "permissions",
            "categories",
            "optional_dates",
            "web_page",
            "invitation",
            "notes",
            "international",
            "safety_plan",
            "toc_agreement",
            "has_results",
        )

    @staticmethod
    def _is_event_sport_manager(user: User | AnonymousUser, event: Event) -> bool:
        """Return whether the user manages the sport of any competition in the event."""
        return any(is_sport_manager(competition.type.sport, user) for competition in event.competitions.all())

    def to_representation(self, instance: Event) -> dict[str, Any]:
        """Hide internal fields unless the user is staff or a manager of the event's organization or sport."""
        data = super().to_representation(instance)
        user = self.context["request"].user
        if not user.is_authenticated or (
            not user.is_superuser
            and not user.is_staff
            and not is_organization_manager(instance.organization, user)
            and not is_area_manager(instance.organization, user)
            and not self._is_event_sport_manager(user, instance)
        ):
            for field in ["locked", "optional_dates", "notes", "safety_plan", "international", "toc_agreement"]:
                data.pop(field, None)
        return data

    @staticmethod
    def validate_toc_agreement(value: bool) -> bool:
        """Require agreeing to the terms and conditions."""
        if not value:
            raise serializers.ValidationError(_("Must agree to the terms and conditions."))
        return value

    # Any: validated data maps each field name to a value of that field's type.
    def validate(self, data: dict[str, Any]) -> dict[str, Any]:
        """
        Checks permissions to create or modify events.

        Users may create and modify events organized by the clubs they
        represent, unless the event is locked by the staff.
        """
        user = self.context["request"].user
        if not user.is_authenticated:
            raise NotAuthenticated(_("User not authenticated"))
        if "date_end" in data and "date_start" in data and data["date_end"] < data["date_start"]:
            raise serializers.ValidationError(_("Start date may not be later than End date."))
        if (
            user.is_superuser
            or user.is_staff
            or (
                (not self.instance or is_area_manager(self.instance.organization, user))
                and ("organization" not in data or is_area_manager(data["organization"], user))
            )
        ):
            return data
        if self.instance:
            for competition in self.instance.competitions.all():
                if is_sport_manager(competition.type.sport, user):
                    return data
        if not (self.instance and is_organization_member(self.instance.organization, user)) and (
            "organization" not in data or not is_organization_member(data["organization"], user)
        ):
            raise PermissionDenied(_("No permission to alter or create an event."))
        if (self.instance and self.instance.locked) or ("locked" in data and data["locked"]):
            raise PermissionDenied(_("No permission to alter or create a locked event."))
        if settings.EVENT_PUBLISH_REQUIRES_STAFF and (
            (not self.instance or not self.instance.public) and "public" in data and data["public"]
        ):
            raise CustomValidation(_("No permission to publish event."), "publish", status.HTTP_403_FORBIDDEN)
        if (not self.instance or not self.instance.approved) and "approved" in data and data["approved"]:
            raise CustomValidation(_("No permission to approve event."), "approved", status.HTTP_403_FORBIDDEN)
        return data


class EventLimitedSerializer(EventSerializer):
    """
    Limited info serializer for events
    """

    class Meta:
        model = Event
        fields = ("id", "name", "description", "date_start", "date_end")


class EventContactSerializer(serializers.ModelSerializer[EventContact], EagerLoadingMixin):
    """
    Serializer for event contacts
    """

    athlete_info = AthleteLimitedSerializer(read_only=True, source="athlete")
    event_info = EventLimitedSerializer(read_only=True, source="event")

    _PREFETCH_RELATED_FIELDS = [
        "athlete",
        "athlete__additional_organizations",
        "athlete__info__sport",
        "athlete__organization",
        "athlete__organization__areas",
        "event",
    ]

    class Meta:
        model = EventContact
        fields = (
            "id",
            "event",
            "event_info",
            "type",
            "athlete",
            "athlete_info",
            "first_name",
            "last_name",
            "email",
            "phone",
        )
        extra_kwargs = {"email": {"required": False}, "phone": {"required": False}}

    # Any: validated data maps each field name to a value of that field's type.
    def validate(self, data: dict[str, Any]) -> dict[str, Any]:
        """Check that the user may change contacts of the event."""
        event = data.get("event", self.instance.event if self.instance else None)
        if event and not EventContact(event=event).has_object_write_permission(self.context["request"]):
            raise PermissionDenied(_("No permission to alter or create an event contact."))
        return data


class EventPatchSchemaSerializer(EventSerializer):
    include_competitions = serializers.BooleanField(
        required=False,
        write_only=True,
        help_text="Apply public, locked, and approved changes to competitions too.",
    )

    class Meta(EventSerializer.Meta):
        fields = EventSerializer.Meta.fields + ("include_competitions",)
