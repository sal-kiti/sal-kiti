"""Divari team and season result calculation."""

from collections import defaultdict
from itertools import groupby

from django.db import transaction

from apps.divari.models import (
    JUNIOR_BOW_TYPES,
    Competition,
    Result,
    Season,
    SeasonResult,
    Team,
    TeamResult,
)

TEAM_SIZE = 3
JUNIOR_TEAM_SIZE = 2
JUNIOR_TEAM_SIZE_FROM_YEAR = 2023


def team_size(bow_type: str, season: Season) -> int:
    """Return the number of archers in a team. Junior teams have two archers from the 2023 season onwards."""
    if bow_type in JUNIOR_BOW_TYPES and season.date_start.year >= JUNIOR_TEAM_SIZE_FROM_YEAR:
        return JUNIOR_TEAM_SIZE
    return TEAM_SIZE


@transaction.atomic
def calculate_team_results(competition: Competition, season: Season) -> None:
    """Replace the competition's team results.

    Each bow type's results are taken best first and split into teams: team 1 gets the best results, team 2 the
    next, and so on. Archers left over without a full team don't count. Missing teams are created at the season's
    start level for the bow type.
    """
    TeamResult.objects.filter(competition=competition).delete()
    teams = {
        (team.bow_type, team.number): team
        for team in Team.objects.filter(organization_id=competition.organization_id, season=season)
    }
    results = (
        Result.objects.filter(competition=competition)
        .order_by("bow_type", "-result")
        .values_list("bow_type", "result")
    )
    team_results = []
    for bow_type, bow_type_results in groupby(results, key=lambda row: row[0]):
        values = [value for _bow_type, value in bow_type_results]
        size = team_size(bow_type, season)
        for index in range(len(values) // size):
            number = index + 1
            team = teams.get((bow_type, number))
            if team is None:
                team = Team.objects.create(
                    organization_id=competition.organization_id,
                    bow_type=bow_type,
                    number=number,
                    season=season,
                    division=getattr(season, f"start_level_{bow_type}"),
                )
            team_results.append(
                TeamResult(competition=competition, team=team, result=sum(values[index * size : number * size]))
            )
    TeamResult.objects.bulk_create(team_results)


@transaction.atomic
def calculate_season_results(season: Season) -> None:
    """Recalculate team results for the season's competitions, then each team's season result.

    A team's season result is the sum of its best ``season.result_count`` team results. A result count below one
    counts all results.
    """
    for competition in Competition.objects.filter(date__gte=season.date_start, date__lte=season.date_end):
        calculate_team_results(competition, season)
    SeasonResult.objects.filter(team__season=season).delete()
    results_by_team: dict[int, list[int]] = defaultdict(list)
    for team_id, value in (
        TeamResult.objects.filter(team__season=season).order_by("team_id", "-result").values_list("team_id", "result")
    ):
        results_by_team[team_id].append(value)
    limit = season.result_count if season.result_count >= 1 else None
    SeasonResult.objects.bulk_create(
        SeasonResult(team=team, result=sum(results_by_team[team.pk][:limit]))
        for team in Team.objects.filter(season=season)
    )
