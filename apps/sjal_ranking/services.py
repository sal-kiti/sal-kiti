"""SJAL archer ranking calculation.

An archer's ranking points are the sum of their best results from the last competitions:

- up to three indoor results (18 m or 25 m),
- up to two or three 70 m results, depending on the division,
- the best 1440 round result divided by two. In divisions that allow it, the 1440 round and the third 70 m
  result are alternatives and only the better one counts.

At most six competitions are counted per archer.
"""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from itertools import groupby
from typing import TypedDict

from django.db.models import QuerySet

from results.models.results import Result

AGE_GROUPS: tuple[str, ...] = ("Y", "N", "17", "T17", "20", "N20", "50", "N50", "60", "N60", "70", "N70", "80", "N80")
INDOOR_TYPES = frozenset({"18m", "25m"})
OUTDOOR_TYPE = "70m"
ROUND_1440_TYPE = "1440"
COMPETITION_TYPES = (*sorted(INDOOR_TYPES), OUTDOOR_TYPE, ROUND_1440_TYPE)
MAX_INDOOR_RESULTS = 3
MAX_COMPETITIONS = 6


def categories(suffix: str, age_groups: Iterable[str] = AGE_GROUPS) -> frozenset[str]:
    """Return category abbreviations for a bow style, e.g. suffix "T" gives "YT", "NT", "17T", …."""
    return frozenset(f"{age_group}{suffix}" for age_group in age_groups)


@dataclass(frozen=True)
class RankingRules:
    """Which results count towards a ranking division.

    ``None`` in a category set means that every category of the division is accepted, and an empty set means
    that the competition type isn't counted at all.
    """

    categories: frozenset[str]
    women: bool | None
    categories_70m: frozenset[str] | None
    categories_1440: frozenset[str] | None
    max_70m_results: int
    third_70m_replaces_1440: bool


RECURVE_OUTDOOR = frozenset({"Y", "N", "20", "N20"})

# Current ranking: men's ("y…") and women's ("n…") divisions for each bow style.
DIVISIONS: dict[str, RankingRules] = {
    "y": RankingRules(categories(""), False, RECURVE_OUTDOOR, frozenset({"Y", "20"}), 3, True),
    "n": RankingRules(categories(""), True, RECURVE_OUTDOOR, frozenset({"N", "N20"}), 3, True),
    "yt": RankingRules(categories("T"), False, categories("T"), frozenset(), 3, False),
    "nt": RankingRules(categories("T"), True, categories("T"), frozenset(), 3, False),
    "yv": RankingRules(categories("V"), False, categories("V"), frozenset({"YV"}), 3, True),
    "nv": RankingRules(categories("V"), True, categories("V"), frozenset({"NV", "20V"}), 3, True),
    "ylb": RankingRules(categories("LB"), False, categories("LB"), frozenset({"YLB"}), 3, True),
    "nlb": RankingRules(categories("LB"), True, categories("LB"), frozenset({"NLB", "20LB"}), 3, True),
    "ytr": RankingRules(categories("TR"), False, categories("TR"), frozenset({"YTR"}), 3, True),
    "ntr": RankingRules(categories("TR"), True, categories("TR"), frozenset({"NTR", "20TR"}), 3, True),
}

# Legacy ranking (v1 endpoint): one division per bow style, for both genders, with a given date range.
LEGACY_DIVISIONS: dict[str, RankingRules] = {
    "recurve": RankingRules(categories("", AGE_GROUPS[:10]), None, RECURVE_OUTDOOR, RECURVE_OUTDOOR, 2, False),
    "compound": RankingRules(categories("T", AGE_GROUPS[:12]), None, None, None, 3, True),
    "barebow": RankingRules(
        categories("V", AGE_GROUPS[:12]) | categories("LB", AGE_GROUPS[:12]) | categories("I", AGE_GROUPS[:12]),
        None,
        None,
        frozenset({"YV", "YLB", "YI", "NV", "NLB"}),
        3,
        True,
    ),
}


class RankingAthlete(TypedDict):
    id: int
    first_name: str
    last_name: str
    organization: str


class RankingEntry(TypedDict, total=False):
    athlete: RankingAthlete
    result: int
    competitions: int
    rank: int


@dataclass
class _Tally:
    total: Decimal = Decimal(0)
    result_1440: Decimal = Decimal(0)
    competitions: int = 0
    indoor_results: int = 0
    outdoor_results: int = 0
    rounds_1440: int = 0


def _accepts(category_set: frozenset[str] | None, category: str) -> bool:
    return category_set is None or category in category_set


def ranking_results(rules: RankingRules, date_start: date, date_end: date) -> QuerySet[Result]:
    """Return the public results that may count towards the ranking, grouped by athlete, best first."""
    results = Result.objects.filter(
        public=True,
        competition__type__abbreviation__in=COMPETITION_TYPES,
        competition__date_end__gte=date_start,
        competition__date_start__lte=date_end,
        athlete__organization__external=False,
        category__abbreviation__in=rules.categories,
    )
    if rules.women is True:
        results = results.filter(athlete__gender="W")
    elif rules.women is False:
        results = results.exclude(athlete__gender="W")
    # athlete_id keeps each athlete's results together even if two athletes have the same name.
    return results.order_by(
        "athlete__last_name", "athlete__first_name", "athlete__sport_id", "athlete_id", "-result"
    ).select_related("athlete__organization", "category", "competition__type")


def _tally(results: Iterable[Result], rules: RankingRules) -> _Tally:
    """Add up one athlete's results, which must be ordered best first."""
    tally = _Tally()
    for result in results:
        value = result.result
        if value is None:
            continue
        competition_type = result.competition.type.abbreviation
        category = result.category.abbreviation
        if competition_type in INDOOR_TYPES and tally.indoor_results < MAX_INDOOR_RESULTS:
            tally.indoor_results += 1
            tally.competitions += 1
            tally.total += value
        elif competition_type == ROUND_1440_TYPE and tally.rounds_1440 < 1:
            if _accepts(rules.categories_1440, category):
                tally.rounds_1440 += 1
                tally.competitions += 1
                tally.result_1440 = value // 2
        elif (
            competition_type == OUTDOOR_TYPE
            and tally.outdoor_results < rules.max_70m_results
            and _accepts(rules.categories_70m, category)
        ):
            tally.outdoor_results += 1
            tally.competitions += 1
            if tally.outdoor_results == 3 and rules.third_70m_replaces_1440:
                # The halved 1440 round sorts before any 70 m result, so it is known here. Count the better of
                # the two, and count the competitions only once.
                if tally.result_1440:
                    tally.competitions -= 1
                tally.total += max(tally.result_1440, value)
            else:
                tally.total += value
        tally.competitions = min(tally.competitions, MAX_COMPETITIONS)
    return tally


def _points(tally: _Tally, rules: RankingRules) -> int:
    if rules.third_70m_replaces_1440 and tally.outdoor_results > 2:
        return int(tally.total)
    return int(tally.total + tally.result_1440)


def _entries(results: Iterable[Result], rules: RankingRules) -> Iterator[RankingEntry]:
    counted = (result for result in results if result.result)
    for _athlete_id, grouped_results in groupby(counted, key=lambda result: result.athlete_id):
        athlete_results = list(grouped_results)
        tally = _tally(athlete_results, rules)
        athlete = athlete_results[0].athlete
        # ranking_results() only returns results of athletes in a (non-external) organization.
        if athlete is None or athlete.organization is None:
            continue
        if tally.total > 0 or tally.result_1440 > 0:
            yield {
                "athlete": {
                    "id": athlete.pk,
                    "first_name": athlete.first_name,
                    "last_name": athlete.last_name,
                    "organization": athlete.organization.abbreviation,
                },
                "result": _points(tally, rules),
                "competitions": tally.competitions,
            }


def rank_entries(entries: Iterable[RankingEntry]) -> list[RankingEntry]:
    """Sort entries by points and add ranks. Equal points share the rank (1, 2, 2, 4)."""
    ranked = sorted(entries, key=lambda entry: entry["result"], reverse=True)
    previous_result: int | None = None
    previous_rank = 0
    for position, entry in enumerate(ranked, start=1):
        if entry["result"] != previous_result:
            previous_rank = position
        entry["rank"] = previous_rank
        previous_result = entry["result"]
    return ranked


def calculate_ranking(rules: RankingRules, date_start: date, date_end: date) -> list[RankingEntry]:
    """Return the ranked list for a division and date range."""
    return rank_entries(_entries(ranking_results(rules, date_start, date_end), rules))
