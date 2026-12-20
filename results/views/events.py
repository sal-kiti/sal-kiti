from typing import Any

from django.conf import settings
from django.db.models import Exists, OuterRef, Prefetch, Q, QuerySet
from django.http import HttpRequest, HttpResponseBase
from django.utils.decorators import method_decorator
from django.views.decorators.vary import vary_on_cookie
from django_filters import rest_framework as filters
from drf_spectacular.utils import extend_schema
from dry_rest_permissions.generics import DRYPermissions
from rest_framework import viewsets
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import BaseSerializer

from results.mixins.eager_loading import eager_load
from results.models.athletes import AthleteInformation
from results.models.events import Event, EventContact
from results.models.results import Result
from results.serializers.events import (
    EventContactSerializer,
    EventPatchSchemaSerializer,
    EventSerializer,
)
from results.utils.pagination import CustomPagePagination


class NumberInFilter(filters.BaseInFilter, filters.NumberFilter):
    pass


class EventFilter(filters.FilterSet):
    """
    Custom filters for the event.
    """

    level = NumberInFilter(field_name="competitions__level__pk", lookup_expr="in")
    type = NumberInFilter(field_name="competitions__type__pk", lookup_expr="in")
    sport = NumberInFilter(field_name="competitions__type__sport__pk", lookup_expr="in")
    until = filters.DateFilter(field_name="date_start", lookup_expr="lte")
    start = filters.DateFilter(field_name="date_start", lookup_expr="gte")
    end = filters.DateFilter(field_name="date_end", lookup_expr="lte")

    class Meta:
        model = Event
        fields = ["level", "name", "organization", "public", "sport", "type", "approved"]


class EventViewSet(viewsets.ModelViewSet[Event]):
    """API endpoint for events.

    list:
    Returns a list of all the existing events.

    retrieve:
    Returns the given event.

    create:
    Creates a new event instance.

    update:
    Updates a given event.

    partial_update:
    Updates a given event.

    destroy:
    Removes the given event.
    """

    pagination_class = CustomPagePagination
    permission_classes = (DRYPermissions,)
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    filter_backends = [filters.DjangoFilterBackend, OrderingFilter, SearchFilter]
    filterset_class = EventFilter
    ordering_fields = ["date_start", "name"]
    search_fields = ("name", "organization__name", "organization__abbreviation")
    include_competitions = False

    def get_queryset(self) -> QuerySet[Event]:
        """
        Restricts the returned information to public events, unless user is
        staff or superuser or user is representing the organizer of the event.
        """
        queryset = super().get_queryset()
        user = self.request.user
        if settings.LIMIT_NON_PUBLIC_EVENT_AND_COMPETITION == "staff":
            if not user.is_superuser and not user.is_staff:
                queryset = queryset.filter(
                    Q(public=True)
                    | Q(organization__group__in=user.groups.all())
                    | Q(organization__areas__manager__in=user.groups.all())
                    | Q(competitions__type__sport__manager__in=user.groups.all())
                )
        elif settings.LIMIT_NON_PUBLIC_EVENT_AND_COMPETITION == "authenticated":
            if not user.is_authenticated:
                queryset = queryset.filter(public=True)
        queryset = eager_load(self.get_serializer_class(), queryset)
        queryset = queryset.annotate(
            has_results=Exists(
                Result.objects.filter(public=True, competition__public=True, competition__event_id=OuterRef("pk"))
            )
        )
        return queryset

    # Any: the URL arguments, passed through to View.dispatch().
    @method_decorator(vary_on_cookie)
    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        return super().dispatch(request, *args, **kwargs)

    @extend_schema(request=EventPatchSchemaSerializer, responses=EventSerializer)
    # Any: the URL arguments, passed through to UpdateModelMixin.partial_update().
    def partial_update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        # A JSON array body isn't a dict; the serializer rejects it with 400.
        if isinstance(request.data, dict):
            self.include_competitions = request.data.get("include_competitions", False)
        return super().partial_update(request, *args, **kwargs)

    def _update_competitions(self, event: Event, param: str, value: object) -> None:
        for competition in event.competitions.all():
            if getattr(competition, param) != value:
                setattr(competition, param, value)
                competition.save()

    def perform_update(self, serializer: BaseSerializer[Event]) -> None:
        event = serializer.instance
        if event is None:
            # update() and partial_update() always create the serializer with the instance.
            raise RuntimeError("perform_update() needs a serializer with an instance.")
        if self.include_competitions:
            for param in ["public", "locked", "approved"]:
                if (
                    serializer.initial_data
                    and param in serializer.initial_data
                    and serializer.initial_data[param] != getattr(event, param)
                ):
                    self._update_competitions(event, param, serializer.initial_data[param])
        elif (
            settings.REMOVE_COMPETITION_APPROVAL_WITH_EVENT
            and event.approved
            and "approved" in serializer.validated_data
            and not serializer.validated_data["approved"]
        ):
            self._update_competitions(event, "approved", serializer.initial_data["approved"])
        elif (
            settings.APPROVE_COMPETITIONS_WITH_EVENT
            and not event.approved
            and "approved" in serializer.validated_data
            and serializer.validated_data["approved"]
        ):
            self._update_competitions(event, "approved", serializer.initial_data["approved"])
        serializer.save()


class EventContactViewSet(viewsets.ModelViewSet[EventContact]):
    """API endpoint for event contacts.

    list:
    Returns a list of all the existing event contacts.

    retrieve:
    Returns the given event contact.

    create:
    Creates a new event contact instance.

    update:
    Updates a given event contact.

    partial_update:
    Updates a given event contact.

    destroy:
    Removes the given event contact.
    """

    permission_classes = (DRYPermissions,)
    queryset = EventContact.objects.all()
    serializer_class = EventContactSerializer
    filter_backends = [filters.DjangoFilterBackend]
    filterset_fields = ["event", "type", "athlete"]

    def get_queryset(self) -> QuerySet[EventContact]:
        """
        Restricts contacts to the organizer and area managers, unless the user is staff or superuser.
        """
        queryset = super().get_queryset()
        user = self.request.user
        if not user.is_superuser and not user.is_staff:
            queryset = queryset.filter(
                Q(event__organization__group__in=user.groups.all())
                | Q(event__organization__areas__manager__in=user.groups.all())
            ).distinct()
        athlete_information_queryset = AthleteInformation.get_visibility_queryset(
            user=self.request.user, queryset=AthleteInformation.objects.all()
        )
        prefetch = [
            Prefetch("athlete__info", queryset=athlete_information_queryset),
        ]
        queryset = eager_load(self.get_serializer_class(), queryset, prefetch=prefetch)
        return queryset
