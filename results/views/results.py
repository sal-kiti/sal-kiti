from collections.abc import Sequence
from datetime import datetime

from django.conf import settings
from django.db.models import Prefetch, Q, QuerySet
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from dry_rest_permissions.generics import DRYPermissions
from rest_framework import exceptions, filters, mixins, viewsets
from rest_framework.filters import BaseFilterBackend
from rest_framework.pagination import BasePagination

from results.mixins.eager_loading import eager_load
from results.models.athletes import AthleteInformation
from results.models.results import Result, ResultPartial
from results.serializers.results import (
    ResultLimitedAggregateSerializer,
    ResultLimitedSerializer,
    ResultPartialSerializer,
    ResultSerializer,
)
from results.serializers.results_detail import ResultDetailSerializer
from results.utils.pagination import CustomPagePagination
from results.utils.result_grouping import sum_best_results_by_athlete


class ResultViewSet(viewsets.ModelViewSet[Result]):
    """API endpoint for results.

    list:
    Returns a list of all the existing results.

    retrieve:
    Returns the given result.

    create:
    Creates a new result instance.

    update:
    Updates a given result.

    partial_update:
    Updates a given result.

    destroy:
    Removes the given result.
    """

    permission_classes = (DRYPermissions,)
    queryset = Result.objects.all()
    serializer_class = ResultSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["competition"]

    def get_queryset(self) -> QuerySet[Result]:
        """
        Limit to results the user may see and prefetch partial results
        """
        queryset = super().get_queryset()
        user = self.request.user
        if not user.is_authenticated:
            queryset = queryset.filter(public=True)
        elif not user.is_superuser and not user.is_staff:
            queryset = queryset.filter(
                Q(public=True)
                | Q(competition__organization__group__in=user.groups.all())
                | Q(competition__organization__areas__manager__in=user.groups.all())
                | Q(competition__type__sport__manager__in=user.groups.all())
            )
        return eager_load(self.get_serializer_class(), queryset)


class ResultPartialViewSet(viewsets.ModelViewSet[ResultPartial]):
    """API endpoint for partial results.

    list:
    Returns a list of all the existing partial results.

    retrieve:
    Returns the given partial result.

    create:
    Creates a new partial result instance.

    update:
    Updates a given partial result.

    partial_update:
    Updates a given partial result.

    destroy:
    Removes the given partial result.
    """

    permission_classes = (DRYPermissions,)
    queryset = ResultPartial.objects.all()
    serializer_class = ResultPartialSerializer

    def get_queryset(self) -> QuerySet[ResultPartial]:
        """
        Filter public results
        """
        queryset = super().get_queryset()
        user = self.request.user
        if not user.is_authenticated:
            queryset = queryset.filter(result__public=True)
        elif not user.is_superuser and not user.is_staff:
            queryset = queryset.filter(
                Q(result__public=True)
                | Q(result__competition__organization__group__in=user.groups.all())
                | Q(result__competition__organization__areas__manager__in=user.groups.all())
                | Q(result__competition__type__sport__manager__in=user.groups.all())
            )
        return queryset


@extend_schema(
    parameters=[
        OpenApiParameter(
            name="athlete",
            type=OpenApiTypes.INT,
            description="Multiple values may be separated by commas.",
        ),
        OpenApiParameter(
            "category",
            type=OpenApiTypes.INT,
            description="Multiple values may be separated by commas.",
        ),
        OpenApiParameter(
            "competition",
            description="Multiple values may be separated by commas.",
            type=OpenApiTypes.INT,
        ),
        OpenApiParameter(
            "division",
            description="Multiple values may be separated by commas.",
            type=OpenApiTypes.INT,
        ),
        OpenApiParameter(
            "level",
            description="Multiple values may be separated by commas.",
            type=OpenApiTypes.INT,
        ),
        OpenApiParameter(
            "organization",
            description="Multiple values may be separated by commas.",
            type=OpenApiTypes.INT,
        ),
        OpenApiParameter(
            "result_gte",
            description="Result greater or equal than.",
            type=OpenApiTypes.NUMBER,
        ),
        OpenApiParameter(
            "result_lte",
            description="Result less or equal than.",
            type=OpenApiTypes.NUMBER,
        ),
        OpenApiParameter(
            "type",
            description="Multiple values may be separated by commas.",
            type=OpenApiTypes.INT,
        ),
        OpenApiParameter(
            "sport",
            description="Multiple values may be separated by commas.",
            type=OpenApiTypes.INT,
        ),
        OpenApiParameter(
            "start_date",
            description="Date in %Y-%m-%d (i.e. 2019-01-01) format.",
            type=OpenApiTypes.STR,
        ),
        OpenApiParameter(
            "end_date",
            description="Date in %Y-%m-%d (i.e. 2019-01-01) format.",
            type=OpenApiTypes.STR,
        ),
        OpenApiParameter(
            "approved",
            description="Limit to approved results.",
            type=OpenApiTypes.BOOL,
        ),
        OpenApiParameter(
            "trial",
            description="Limit to trial competitions.",
            type=OpenApiTypes.BOOL,
        ),
        OpenApiParameter(
            "external",
            description="Include external athletes.",
            type=OpenApiTypes.BOOL,
        ),
        OpenApiParameter(
            "group_results",
            description="Sum of x best results by athlete.",
            type=OpenApiTypes.INT,
        ),
        OpenApiParameter(
            "fields",
            description="Include only fields in results. Use != for excluding fields.",
            type=OpenApiTypes.STR,
        ),
    ]
)
class ResultList(mixins.ListModelMixin, viewsets.GenericViewSet[Result]):
    """API endpoint for retrieving result lists.

    group_results returns limited information, including only athlete and result.

    retrieve:
    Returns the result list
    """

    # Declared wider than the values: get_queryset turns pagination and ordering off for some queries.
    pagination_class: type[BasePagination] | None = CustomPagePagination
    permission_classes = (DRYPermissions,)
    queryset = Result.objects.all()
    filter_backends: Sequence[type[BaseFilterBackend]] = (filters.OrderingFilter,)
    ordering_fields = ("competition__date_start", "category", "position", "result")
    ordering = "-result"
    serializer_class = ResultLimitedSerializer

    def get_queryset(self) -> QuerySet[Result]:
        """
        Custom filtering with query parameters.
        """
        queryset = super().get_queryset()
        user = self.request.user
        if not user.is_authenticated:
            queryset = queryset.filter(public=True)
        elif not user.is_superuser and not user.is_staff:
            queryset = queryset.filter(
                Q(public=True)
                | Q(competition__organization__group__in=user.groups.all())
                | Q(competition__organization__areas__manager__in=user.groups.all())
                | Q(competition__type__sport__manager__in=user.groups.all())
            )
        try:
            competition = self.request.query_params.get("competition", None)
            if competition and int(competition) >= 0:
                queryset = queryset.filter(competition=int(competition))
                self.pagination_class = None

            athlete = self.request.query_params.get("athlete", None)
            if athlete and int(athlete) >= 0:
                queryset = queryset.filter(athlete__pk=athlete)
                self.pagination_class = None

            sport = self.request.query_params.get("sport", None)
            if sport:
                sport_list = [int(c) for c in sport.split(",")]
                queryset = queryset.filter(competition__type__sport__pk__in=sport_list)

            category = self.request.query_params.get("category", None)
            if category:
                category_list = [int(c) for c in category.split(",")]
                queryset = queryset.filter(category__pk__in=category_list)

            competition_level = self.request.query_params.get("level", None)
            if competition_level:
                competition_level_list = [int(c) for c in competition_level.split(",")]
                queryset = queryset.filter(competition__level__pk__in=competition_level_list)

            competition_type = self.request.query_params.get("type", None)
            if competition_type:
                competition_type_list = [int(c) for c in competition_type.split(",")]
                queryset = queryset.filter(competition__type__pk__in=competition_type_list)

            division = self.request.query_params.get("division", None)
            if division:
                division_list = [int(c) for c in division.split(",")]
                queryset = queryset.filter(category__division__pk__in=division_list)

            organization = self.request.query_params.get("organization", None)
            if organization:
                organization_list = [int(c) for c in organization.split(",")]
                queryset = queryset.filter(organization__in=organization_list)

            result_gte = self.request.query_params.get("result_gte", None)
            if result_gte:
                queryset = queryset.filter(result__gte=float(result_gte))

            result_lte = self.request.query_params.get("result_lte", None)
            if result_lte:
                queryset = queryset.filter(result__lte=float(result_lte))

            start_date = self.request.query_params.get("start", None)
            if start_date:
                queryset = queryset.filter(competition__date_end__gte=datetime.strptime(start_date, "%Y-%m-%d").date())

            end_date = self.request.query_params.get("end", None)
            if end_date:
                queryset = queryset.filter(competition__date_start__lte=datetime.strptime(end_date, "%Y-%m-%d").date())

            approved = self.request.query_params.get("approved", False)
            if approved:
                queryset = queryset.filter(approved=True)

            trial = self.request.query_params.get("trial", False)
            if trial:
                queryset = queryset.filter(competition__trial=True)

            external = self.request.query_params.get("external", False)
            if not external:
                queryset = queryset.exclude(organization__external=True)

            gender = self.request.query_params.get("gender", None)
            if gender and gender in getattr(settings, "GENDER_IN_RESULT_LIST_FILTERING", []):
                queryset = queryset.filter(athlete__gender=gender)

        except ValueError:
            raise exceptions.ParseError() from None

        group_results = self.request.query_params.get("group_results", None)
        if group_results and group_results.isdigit() and int(group_results) > 0:
            # Remove team results as we group by athlete id
            queryset = queryset.exclude(team=True)
            self.serializer_class = ResultLimitedAggregateSerializer
            # The grouped query sets its own order.
            self.filter_backends = ()
            queryset = sum_best_results_by_athlete(queryset, int(group_results))
        athlete_information_queryset = AthleteInformation.get_visibility_queryset(
            user=self.request.user, queryset=AthleteInformation.objects.all()
        )
        prefetch = [Prefetch("athlete__info", queryset=athlete_information_queryset)]
        queryset = eager_load(self.get_serializer_class(), queryset, prefetch=prefetch)
        return queryset


class ResultDetailViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet[Result]):
    """API endpoint for retrieving detailed result information.

    retrieve:
    Returns the detailed information, including partial results, for a single result.
    """

    permission_classes = (DRYPermissions,)
    queryset = Result.objects.all()
    serializer_class = ResultDetailSerializer

    def get_queryset(self) -> QuerySet[Result]:
        """
        Filter public results
        """
        queryset = super().get_queryset()
        user = self.request.user
        if not user.is_authenticated:
            queryset = queryset.filter(public=True)
        elif not user.is_superuser and not user.is_staff:
            queryset = queryset.filter(
                Q(public=True)
                | Q(competition__organization__group__in=user.groups.all())
                | Q(competition__organization__areas__manager__in=user.groups.all())
                | Q(competition__type__sport__manager__in=user.groups.all())
            )
        return queryset
