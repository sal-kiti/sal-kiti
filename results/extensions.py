from typing import TYPE_CHECKING

from drf_spectacular.extensions import OpenApiSerializerFieldExtension
from drf_spectacular.utils import Direction

if TYPE_CHECKING:
    from drf_spectacular.openapi import AutoSchema


# drf-spectacular's OpenApiGeneratorExtension.__init_subclass__ is untyped, so subclassing it is an untyped call.
class DRYPermissionsFieldFieldFix(OpenApiSerializerFieldExtension):  # type: ignore[no-untyped-call]
    """
    Fix for DRYPermissionsField to generate correct schema.
    """

    target_class = "dry_rest_permissions.generics.DRYPermissionsField"

    def map_serializer_field(self, auto_schema: "AutoSchema", direction: Direction) -> dict[str, object]:
        return {
            "type": "object",
            "properties": {
                "create": {"type": "boolean"},
                "update": {"type": "boolean"},
                "write": {"type": "boolean"},
                "read": {"type": "boolean"},
            },
        }
