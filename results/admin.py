from django.contrib import admin
from django.db.models import Q, QuerySet
from django.http import HttpRequest
from django.utils import timezone

from results.models.athletes import Athlete, AthleteInformation
from results.models.categories import Category, CategoryForCompetitionType, Division
from results.models.competitions import (
    Competition,
    CompetitionLayout,
    CompetitionLevel,
    CompetitionResultType,
    CompetitionType,
)
from results.models.events import Event
from results.models.organizations import Area, Organization
from results.models.records import Record, RecordLevel
from results.models.results import Result, ResultPartial
from results.models.sports import Sport
from results.models.statistics import StatisticsLink
from results.utils.admin import ModelAdmin


class AreaAdmin(ModelAdmin[Area]):
    list_display = ["name", "abbreviation"]
    search_fields = ["name", "abbreviation"]


admin.site.register(Area, AreaAdmin)


class AthleteAdmin(ModelAdmin[Athlete]):
    list_display = ["sport_id", "first_name", "last_name", "organization"]
    list_filter = ["no_auto_update", "gender", "organization"]
    search_fields = ["sport_id", "first_name", "last_name"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[Athlete]:
        queryset = super().get_queryset(request)
        queryset = queryset.prefetch_related("organization")
        return queryset


admin.site.register(Athlete, AthleteAdmin)


class ActiveListFilter(admin.SimpleListFilter):
    title = "Show only currently active information"
    parameter_name = "date_start"

    def lookups(self, request: HttpRequest, model_admin: ModelAdmin[AthleteInformation]) -> tuple[tuple[str, str]]:
        return (("active", "Active"),)

    def queryset(self, request: HttpRequest, queryset: QuerySet[AthleteInformation]) -> QuerySet[AthleteInformation]:
        if self.value() == "active":
            return queryset.filter(
                (Q(date_start__lte=timezone.now()) | Q(date_start__isnull=True)),
                (Q(date_end__gte=timezone.now()) | Q(date_end__isnull=True)),
            )
        return queryset


class AthleteInformationAdmin(ModelAdmin[AthleteInformation]):
    autocomplete_fields = ["athlete"]
    list_display = ["athlete", "type", "value", "date_start", "date_end", "visibility"]
    list_filter = ["type", "visibility", ActiveListFilter, "value"]
    search_fields = ["athlete__sport_id", "athlete__first_name", "athlete__last_name"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[AthleteInformation]:
        queryset = super().get_queryset(request)
        queryset = queryset.prefetch_related("athlete", "athlete__organization")
        return queryset


admin.site.register(AthleteInformation, AthleteInformationAdmin)


class CategoryAdmin(ModelAdmin[Category]):
    autocomplete_fields = ["sport"]
    list_display = ["sport", "name", "abbreviation", "gender", "min_age", "max_age", "team"]
    list_filter = ["sport", "team", "gender", "historical"]
    search_fields = ["name", "abbreviation"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[Category]:
        queryset = super().get_queryset(request)
        queryset = queryset.prefetch_related("sport")
        return queryset


admin.site.register(Category, CategoryAdmin)


class CategoryForCompetitionTypeAdmin(ModelAdmin[CategoryForCompetitionType]):
    autocomplete_fields = ["category", "type"]
    list_display = ["category", "type", "max_result", "min_result"]
    list_filter = ["type"]
    search_fields = ["category__abbreviation", "category__name", "type__abbreviation", "type__name"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[CategoryForCompetitionType]:
        queryset = super().get_queryset(request)
        queryset = queryset.prefetch_related("category__sport", "type__sport")
        return queryset


admin.site.register(CategoryForCompetitionType, CategoryForCompetitionTypeAdmin)


class CompetitionAdmin(ModelAdmin[Competition]):
    autocomplete_fields = ["organization", "event", "type", "level"]
    list_display = [
        "name",
        "date_start",
        "date_end",
        "type__abbreviation",
        "level__abbreviation",
        "organization__abbreviation",
    ]
    list_filter = ["approved", "public", "locked", "trial", "type__sport", "level", "type__abbreviation"]
    search_fields = ["name", "date_start"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[Competition]:
        queryset = super().get_queryset(request)
        queryset = queryset.prefetch_related("type", "type__sport", "level", "organization")
        return queryset


admin.site.register(Competition, CompetitionAdmin)


class CompetitionLevelAdmin(ModelAdmin[CompetitionLevel]):
    list_display = ["name", "abbreviation"]
    list_filter = ["historical"]
    search_fields = ["name", "abbreviation"]


admin.site.register(CompetitionLevel, CompetitionLevelAdmin)


class CompetitionResultTypeAdmin(ModelAdmin[CompetitionResultType]):
    autocomplete_fields = ["competition_type"]
    list_display = ["competition_type", "name", "abbreviation", "max_result", "min_result", "records"]
    list_filter = ["records", "competition_type__sport"]
    search_fields = ["competition_type__name", "competition_type__abbreviation", "name", "abbreviation"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[CompetitionResultType]:
        queryset = super().get_queryset(request)
        queryset = queryset.prefetch_related("competition_type__sport")
        return queryset


admin.site.register(CompetitionResultType, CompetitionResultTypeAdmin)


class CompetitionTypeAdmin(ModelAdmin[CompetitionType]):
    list_display = ["sport", "name", "abbreviation"]
    list_filter = ["sport", "historical"]
    search_fields = ["name", "abbreviation"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[CompetitionType]:
        queryset = super().get_queryset(request)
        queryset = queryset.prefetch_related("sport")
        return queryset


admin.site.register(CompetitionType, CompetitionTypeAdmin)


class CompetitionLayoutAdmin(ModelAdmin[CompetitionLayout]):
    list_display = ["type", "label", "name", "block", "row", "col"]
    list_filter = ["type"]
    search_fields = ["type", "label", "name"]


admin.site.register(CompetitionLayout, CompetitionLayoutAdmin)


class DivisionAdmin(ModelAdmin[Division]):
    list_display = ["name", "abbreviation"]
    list_filter = ["sport", "historical"]
    search_fields = ["name", "abbreviation"]


admin.site.register(Division, DivisionAdmin)


class EventAdmin(ModelAdmin[Event]):
    autocomplete_fields = ["organization"]
    list_display = ["name", "date_start", "date_end", "approved", "public", "locked"]
    list_filter = ["approved", "public", "locked"]
    search_fields = ["name", "date_start"]


admin.site.register(Event, EventAdmin)


class OrganizationAdmin(ModelAdmin[Organization]):
    search_fields = ["name", "abbreviation"]
    list_filter = ["areas", "external", "historical"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[Organization]:
        queryset = super().get_queryset(request)
        queryset = queryset.prefetch_related("areas")
        return queryset


admin.site.register(Organization, OrganizationAdmin)


class RecordAdmin(ModelAdmin[Record]):
    autocomplete_fields = ["result", "partial_result", "level", "type", "category"]
    list_display = ["result", "partial_result", "level", "type", "category", "date_start", "date_end"]
    list_filter = ["level", "type", "category", "historical"]
    search_fields = ["result__competition__name", "result__result", "result__competition__date_start"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[Record]:
        queryset = super().get_queryset(request)
        queryset = queryset.prefetch_related(
            "result__competition",
            "partial_result__result",
            "partial_result__result__competition",
            "partial_result__type__competition_type",
            "partial_result__type__competition_type__sport",
            "type__sport",
            "category__sport",
        )
        return queryset


admin.site.register(Record, RecordAdmin)


class RecordLevelAdmin(ModelAdmin[RecordLevel]):
    autocomplete_fields = ["levels", "types"]
    list_display = ["name", "abbreviation"]
    list_filter = ["base", "partial", "personal", "team", "decimals", "historical", "area"]
    search_fields = ["name", "abbreviation"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[RecordLevel]:
        queryset = super().get_queryset(request)
        queryset = queryset.prefetch_related("types__sport")
        return queryset


admin.site.register(RecordLevel, RecordLevelAdmin)


class ResultAdmin(ModelAdmin[Result]):
    autocomplete_fields = [
        "athlete",
        "competition",
        "organization",
        "category",
        "elimination_category",
        "team_members",
    ]
    list_display = ["competition__name", "first_name", "last_name", "result"]
    list_filter = ["public", "approved", "team"]
    search_fields = ["athlete__sport_id", "athlete__first_name", "athlete__last_name", "competition__name"]

    def get_queryset(self, request: HttpRequest) -> QuerySet[Result]:
        queryset = super().get_queryset(request)
        queryset = queryset.prefetch_related("competition")
        return queryset


admin.site.register(Result, ResultAdmin)


class ResultPartialAdmin(ModelAdmin[ResultPartial]):
    autocomplete_fields = ["result", "type"]
    list_display = ["result_id", "result__competition__type__abbreviation", "type__abbreviation", "order", "value"]
    search_fields = [
        "result__athlete__sport_id",
        "result__athlete__first_name",
        "result__athlete__last_name",
        "result__competition__name",
        "result__id",
    ]

    def get_queryset(self, request: HttpRequest) -> QuerySet[ResultPartial]:
        queryset = super().get_queryset(request)
        queryset = queryset.prefetch_related("result", "result__competition", "result__competition__type", "type")
        return queryset


admin.site.register(ResultPartial, ResultPartialAdmin)


class SportAdmin(ModelAdmin[Sport]):
    list_display = ["name", "abbreviation", "order"]
    list_filter = ["historical"]
    search_fields = ["name", "abbreviation"]


admin.site.register(Sport, SportAdmin)


class StatisticsLinkAdmin(ModelAdmin[StatisticsLink]):
    list_display = [
        "group",
        "name",
        "highlight",
        "order",
        "public",
    ]
    list_filter = ["public", "group"]
    search_fields = ["group", "name"]


admin.site.register(StatisticsLink, StatisticsLinkAdmin)
