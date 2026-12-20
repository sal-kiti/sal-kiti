from django.contrib import admin

from apps.divari.models import Competition, Result, Season, Team
from results.utils.admin import ModelAdmin


class CompetitionAdmin(ModelAdmin[Competition]):
    list_display = ["organization", "date"]
    list_select_related = ["organization"]
    search_fields = ["organization__name", "organization__abbreviation", "date"]


admin.site.register(Competition, CompetitionAdmin)


class SeasonAdmin(ModelAdmin[Season]):
    list_display = ["name", "date_start", "date_end", "result_count"]
    search_fields = ["name", "date_start", "date_end"]


admin.site.register(Season, SeasonAdmin)


class TeamAdmin(ModelAdmin[Team]):
    list_display = ["season", "organization", "bow_type", "number", "division"]
    list_select_related = ["season", "organization"]
    search_fields = ["organization__name", "organization__abbreviation", "bow_type", "season__name"]


admin.site.register(Team, TeamAdmin)


class ResultAdmin(ModelAdmin[Result]):
    list_display = ["competition", "bow_type", "target_type", "athlete", "result"]
    list_select_related = ["competition__organization"]
    search_fields = ["competition__organization__name", "bow_type", "athlete"]


admin.site.register(Result, ResultAdmin)
