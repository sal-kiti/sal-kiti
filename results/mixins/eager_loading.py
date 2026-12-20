"""Serializer mixin that adds select_related and prefetch_related to a queryset."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, ClassVar, TypeAlias, TypeVar

from django.db.models import Model, Prefetch, QuerySet

_ModelT = TypeVar("_ModelT", bound=Model)
if TYPE_CHECKING:
    # Any: a prefetch of any related model and queryset. Prefetch is generic only in the stubs.
    _PrefetchLookup: TypeAlias = str | Prefetch[Any, Any, Any]


class EagerLoadingMixin:
    """Load the serializer's related objects with the queryset, to avoid N+1 queries.

    Based on http://ses4j.github.io/2015/11/23/optimizing-slow-django-rest-framework-performance/
    """

    # Set in the serializer when needed.
    _SELECT_RELATED_FIELDS: ClassVar[Sequence[str]]
    _PREFETCH_RELATED_FIELDS: ClassVar[Sequence[_PrefetchLookup]]

    @classmethod
    def setup_eager_loading(
        cls, queryset: QuerySet[_ModelT], prefetch: Sequence[_PrefetchLookup] | None = None
    ) -> QuerySet[_ModelT]:
        """Add the serializer's select_related and prefetch_related fields to the queryset.

        :param prefetch: lookups to prefetch in addition to ``_PREFETCH_RELATED_FIELDS``.
        """
        if hasattr(cls, "_SELECT_RELATED_FIELDS"):
            queryset = queryset.select_related(*cls._SELECT_RELATED_FIELDS)
        if hasattr(cls, "_PREFETCH_RELATED_FIELDS"):
            if prefetch:
                queryset = queryset.prefetch_related(*prefetch, *cls._PREFETCH_RELATED_FIELDS)
            else:
                queryset = queryset.prefetch_related(*cls._PREFETCH_RELATED_FIELDS)
        return queryset


def eager_load(
    serializer_class: type[object], queryset: QuerySet[_ModelT], prefetch: Sequence[_PrefetchLookup] | None = None
) -> QuerySet[_ModelT]:
    """Set up eager loading on the queryset with the view's serializer class.

    Views get their serializer class from ``get_serializer_class()``, which isn't typed as using the mixin.

    :raises TypeError: if the serializer class doesn't use :class:`EagerLoadingMixin`.
    """
    if not issubclass(serializer_class, EagerLoadingMixin):
        raise TypeError(f"{serializer_class.__name__} doesn't use EagerLoadingMixin.")
    return serializer_class.setup_eager_loading(queryset, prefetch)
