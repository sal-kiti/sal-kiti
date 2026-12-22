from typing import Any

from django.utils.translation import gettext_lazy as _
from dry_rest_permissions.generics import DRYPermissionsField
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from results.mixins.eager_loading import EagerLoadingMixin
from results.models.categories import Category
from results.models.records import Record, RecordLevel
from results.utils.permissions import is_sport_manager


class RecordSerializer(serializers.ModelSerializer[Record]):
    """
    Serializer for records.
    """

    permissions = DRYPermissionsField()

    class Meta:
        model = Record
        fields = (
            "id",
            "result",
            "partial_result",
            "level",
            "type",
            "category",
            "approved",
            "date_start",
            "date_end",
            "info",
            "historical",
            "permissions",
        )

    # Any: validated data maps each field name to a value of that field's type.
    def validate(self, data: dict[str, Any]) -> dict[str, Any]:
        """Allow staff to change records, and area and sport managers to change only approval and historical status."""
        user = self.context["request"].user
        if user.is_superuser or user.is_staff:
            return data
        if (
            not self.instance
            or [i for i in list(data.keys()) if i not in ["approved", "historical"]] != []
            or not (
                self.instance.level.area
                and self.instance.level.area.manager
                and self.instance.level.area.manager in user.groups.all()
                or is_sport_manager(self.instance.type.sport, user)
            )
        ):
            raise PermissionDenied(_("No permission to alter or create a record."))
        return data


class RecordLimitedSerializer(RecordSerializer):
    """
    Serializer for limited records.
    """

    permissions = DRYPermissionsField()

    level = serializers.SlugRelatedField[RecordLevel](read_only=True, slug_field="abbreviation")
    category = serializers.SlugRelatedField[Category](read_only=True, slug_field="abbreviation")

    class Meta:
        model = Record
        fields = ("id", "level", "approved", "partial_result", "category", "date_end", "historical")


class RecordLevelSerializer(serializers.ModelSerializer[RecordLevel], EagerLoadingMixin):
    """
    Serializer for record levels.
    """

    permissions = DRYPermissionsField()

    _PREFETCH_RELATED_FIELDS = ["levels", "types"]

    class Meta:
        model = RecordLevel
        fields = (
            "id",
            "name",
            "abbreviation",
            "levels",
            "types",
            "personal",
            "team",
            "decimals",
            "historical",
            "permissions",
        )
