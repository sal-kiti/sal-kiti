from typing import Any

from django.conf import settings
from django.db.models import Exists, OuterRef, Q, QuerySet
from django.http import HttpRequest, HttpResponseBase
from django.utils.decorators import method_decorator
from django.views.decorators.vary import vary_on_cookie
from django_filters import rest_framework as filters
from dry_rest_permissions.generics import DRYPermissions
from rest_framework import viewsets
from rest_framework.filters import OrderingFilter, SearchFilter

from results.mixins.eager_loading import eager_load
from results.models.competitions import (
    Competition,
    CompetitionLayout,
    CompetitionLevel,
    CompetitionResultType,
    CompetitionType,
)
from results.models.results import Result
from results.serializers.competitions import (
    CompetitionLayoutSerializer,
    CompetitionLevelSerializer,
    CompetitionResultTypeSerializer,
    CompetitionSerializer,
    CompetitionTypeSerializer,
)
from results.utils.pagination import CustomPagePagination


class NumberInFilter(filters.BaseInFilter, filters.NumberFilter):
    pass


class CompetitionFilter(filters.FilterSet):
    """
    Custom filters for a competition.
    """

    level = NumberInFilter(field_name="level__pk", lookup_expr="in")
    type = NumberInFilter(field_name="type__pk", lookup_expr="in")
    sport = NumberInFilter(field_name="type__sport__pk", lookup_expr="in")
    until = filters.DateFilter(field_name="date_start", lookup_expr="lte")
    start = filters.DateFilter(field_name="date_start", lookup_expr="gte")
    end = filters.DateFilter(field_name="date_end", lookup_expr="lte")

    class Meta:
        model = Competition
        fields = ["end", "event", "level", "organization", "public", "sport", "start", "trial", "type", "approved"]


class CompetitionViewSet(viewsets.ModelViewSet[Competition]):
    """
    API endpoint for competitions.

    list:
    Returns a list of all the existing competitions.

    retrieve:
    Returns the given competition.

    create:
    Creates a new competition instance.

    update:
    Updates a given competition.

    partial_update:
    Updates a given competition.

    destroy:
    Removes the given competition.
    """

    permission_classes = (DRYPermissions,)
    pagination_class = CustomPagePagination
    queryset = Competition.objects.all()
    serializer_class = CompetitionSerializer
    filter_backends = [filters.DjangoFilterBackend, OrderingFilter, SearchFilter]
    filterset_class = CompetitionFilter
    ordering_fields = ["date_start", "name"]
    search_fields = ("name", "organization__name", "organization__abbreviation")

    def get_queryset(self) -> QuerySet[Competition]:
        """
        Restricts the returned information to public competitions, unless user is
        staff or superuser or user is representing the organizer of the competition.
        """
        queryset = super().get_queryset()
        user = self.request.user
        if settings.LIMIT_NON_PUBLIC_EVENT_AND_COMPETITION == "staff":
            if not user.is_superuser and not user.is_staff:
                queryset = queryset.filter(
                    Q(public=True)
                    | Q(organization__group__in=user.groups.all())
                    | Q(organization__areas__manager__in=user.groups.all())
                    | Q(type__sport__manager__in=user.groups.all())
                )
        elif settings.LIMIT_NON_PUBLIC_EVENT_AND_COMPETITION == "authenticated":
            if not user.is_authenticated:
                queryset = queryset.filter(public=True)
        queryset = eager_load(self.get_serializer_class(), queryset)
        queryset = queryset.annotate(
            has_results=Exists(Result.objects.filter(public=True, competition_id=OuterRef("pk")))
        )
        return queryset

    # Any: the URL arguments, passed through to View.dispatch().
    @method_decorator(vary_on_cookie)
    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        return super().dispatch(request, *args, **kwargs)


class CompetitionLevelViewSet(viewsets.ModelViewSet[CompetitionLevel]):
    """API endpoint for competition levels.

    list:
    Returns a list of all the existing competition levels.

    retrieve:
    Returns the given competition level.

    create:
    Creates a new competition level instance.

    update:
    Updates a given competition level.

    partial_update:
    Updates a given competition level.

    destroy:
    Removes the given competition level.
    """

    permission_classes = (DRYPermissions,)
    queryset = CompetitionLevel.objects.all()
    serializer_class = CompetitionLevelSerializer


class CompetitionTypeViewSet(viewsets.ModelViewSet[CompetitionType]):
    """API endpoint for competition types.

    list:
    Returns a list of all the existing competition types.

    retrieve:
    Returns the given competition type.

    create:
    Creates a new competition type instance.

    update:
    Updates a given competition type.

    partial_update:
    Updates a given competition type.

    destroy:
    Removes the given competition type.
    """

    permission_classes = (DRYPermissions,)
    queryset = CompetitionType.objects.all()
    serializer_class = CompetitionTypeSerializer
    filter_backends = [filters.DjangoFilterBackend]
    filterset_fields = ["sport"]


class CompetitionLayoutViewSet(viewsets.ModelViewSet[CompetitionLayout]):
    """API endpoint for competition layouts.

    list:
    Returns a list of all the existing competition layouts.

    retrieve:
    Returns the given competition layout.

    create:
    Creates a new competition layout instance.

    update:
    Updates a given competition layout.

    partial_update:
    Updates a given competition layout.

    destroy:
    Removes the given competition layout.
    """

    permission_classes = (DRYPermissions,)
    queryset = CompetitionLayout.objects.all()
    serializer_class = CompetitionLayoutSerializer
    filter_backends = [filters.DjangoFilterBackend]
    filterset_fields = ["type"]


class CompetitionResultTypeViewSet(viewsets.ModelViewSet[CompetitionResultType]):
    """API endpoint for competition result types.

    list:
    Returns a list of all the existing competition result types.

    retrieve:
    Returns the given competition result type.

    create:
    Creates a new competition result type instance.

    update:
    Updates a given competition result type.

    partial_update:
    Updates a given competition result type.

    destroy:
    Removes the given competition result type.
    """

    permission_classes = (DRYPermissions,)
    queryset = CompetitionResultType.objects.all()
    serializer_class = CompetitionResultTypeSerializer
    filter_backends = [filters.DjangoFilterBackend]
    filterset_fields = ["competition_type"]
