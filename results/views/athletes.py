from datetime import date
from typing import Any

from django.db.models import Prefetch, QuerySet
from django.http import HttpRequest, HttpResponseBase
from django.utils.decorators import method_decorator
from django.views.decorators.vary import vary_on_cookie
from django_filters.rest_framework import DjangoFilterBackend
from dry_rest_permissions.generics import DRYPermissions
from rest_framework import filters, viewsets

from results.mixins.eager_loading import eager_load
from results.models.athletes import Athlete, AthleteInformation
from results.serializers.athletes import (
    AthleteInformationSerializer,
    AthleteLimitedSerializer,
    AthleteSerializer,
)
from results.utils.pagination import CustomPagePagination


class AthleteViewSet(viewsets.ModelViewSet[Athlete]):
    """API endpoint for athletes.

    Model: :class:`..models.athletes.Athlete`

    Date of birth and gender are only available for staff of superusers. They are also masked for everyone
    not in UNMASKED_ATHLETE_USERS settings group, except in POST requests.

    Creation of athletes in external organizations is allowed for any logged in user.

    list:
    Returns a list of all the existing athletes.

    retrieve:
    Returns the given athlete.

    create:
    Creates a new athlete instance.

    update:
    Updates a given athlete.

    partial_update:
    Updates a given athlete.

    destroy:
    Removes the given athlete.
    """

    permission_classes = (DRYPermissions,)
    pagination_class = CustomPagePagination
    queryset = Athlete.objects.all().order_by("sport_id")
    serializer_class = AthleteSerializer
    filter_backends = [filters.SearchFilter, DjangoFilterBackend]
    search_fields = ("first_name", "last_name", "sport_id")
    filterset_fields = ["sport_id", "first_name", "last_name", "organization__id", "organization__abbreviation"]

    def get_queryset(self) -> QuerySet[Athlete]:
        """
        Custom filtering with query parameters.
        """
        queryset = Athlete.objects.all()
        info = self.request.query_params.get("info", None)
        if info:
            visibility = AthleteInformation.get_visibility(self.request.user)
            sport = self.request.query_params.get("sport", None)
            if sport:
                queryset = queryset.filter(
                    info__type=info,
                    info__date_end__gte=date.today(),
                    info__date_start__lte=date.today(),
                    info__visibility__in=visibility,
                    info__sport_id=sport,
                )
            else:
                queryset = queryset.filter(
                    info__type=info,
                    info__date_end__gte=date.today(),
                    info__date_start__lte=date.today(),
                    info__visibility__in=visibility,
                )
        athlete_information_queryset = AthleteInformation.get_visibility_queryset(
            user=self.request.user, queryset=AthleteInformation.objects.all()
        )
        prefetch = [Prefetch("info", queryset=athlete_information_queryset)]
        queryset = eager_load(self.get_serializer_class(), queryset, prefetch=prefetch).distinct()
        return queryset

    def get_serializer_class(self) -> type[AthleteSerializer]:
        """
        Returns limited information unless user is staff or superuser.
        """
        if self.request and (self.request.user.is_staff or self.request.user.is_superuser):
            return AthleteSerializer
        return AthleteLimitedSerializer

    # Any: the URL arguments, passed through to View.dispatch().
    @method_decorator(vary_on_cookie)
    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        return super().dispatch(request, *args, **kwargs)


class AthleteInformationViewSet(viewsets.ModelViewSet[AthleteInformation]):
    """API endpoint for athlete information.

    Only public information is available for users without staff or superuser status.

    list:
    Returns a list of all the existing athletes information.

    retrieve:
    Returns the given athlete information.

    create:
    Creates a new athlete information instance.

    update:
    Updates a given athlete information.

    partial_update:
    Updates a given athlete information.

    destroy:
    Removes the given athlete information.
    """

    permission_classes = (DRYPermissions,)
    queryset = AthleteInformation.objects.all()
    serializer_class = AthleteInformationSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["athlete"]

    def get_queryset(self) -> QuerySet[AthleteInformation]:
        """
        Restricts the returned information to public values, unless user is
        staff or superuser.
        """
        queryset = super().get_queryset()
        return AthleteInformation.get_visibility_queryset(self.request.user, queryset)

    # Any: the URL arguments, passed through to View.dispatch().
    @method_decorator(vary_on_cookie)
    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        return super().dispatch(request, *args, **kwargs)
