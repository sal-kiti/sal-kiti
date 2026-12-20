# Type stubs for django-dry-rest-permissions 1.2.0, for the parts SAL Kiti uses. The package's own annotations
# leave the decorators and DRYPermissionsField untyped.
from collections.abc import Callable, Sequence
from typing import Any, TypeVar

from django.db.models import Model, QuerySet
from rest_framework import fields, filters, permissions
from rest_framework.request import Request
from rest_framework.views import APIView

_PermissionMethod = TypeVar("_PermissionMethod", bound=Callable[..., bool])

class DRYPermissionFiltersBase(filters.BaseFilterBackend):
    action_routing: bool
    def filter_queryset(self, request: Request, queryset: QuerySet[Any], view: APIView) -> QuerySet[Any]: ...
    def filter_list_queryset(self, request: Request, queryset: QuerySet[Any], view: APIView) -> QuerySet[Any]: ...

class DRYPermissions(permissions.BasePermission):
    global_permissions: bool
    object_permissions: bool
    partial_update_is_update: bool
    def has_permission(self, request: Request, view: APIView) -> bool: ...
    def has_object_permission(self, request: Request, view: APIView, obj: Model) -> bool: ...

class DRYGlobalPermissions(DRYPermissions): ...
class DRYObjectPermissions(DRYPermissions): ...

class DRYPermissionsField(fields.Field[dict[str, bool], None, dict[str, bool], Any]):
    default_actions: list[str]
    def __init__(
        self,
        actions: Sequence[str] | None = None,
        additional_actions: Sequence[str] | None = None,
        global_only: bool = False,
        object_only: bool = False,
        **kwargs: Any,
    ) -> None: ...

class DRYGlobalPermissionsField(fields.Field[dict[str, bool], None, dict[str, bool], Any]):
    def __init__(
        self, actions: Sequence[str] | None = None, additional_actions: Sequence[str] | None = None, **kwargs: Any
    ) -> None: ...

def allow_staff_or_superuser(func: _PermissionMethod) -> _PermissionMethod: ...
def authenticated_users(func: _PermissionMethod) -> _PermissionMethod: ...
def unauthenticated_users(func: _PermissionMethod) -> _PermissionMethod: ...
