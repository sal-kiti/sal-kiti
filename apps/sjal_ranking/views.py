from datetime import date, datetime

from dateutil.relativedelta import relativedelta
from django.http import JsonResponse
from django.views.decorators.cache import cache_page
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.decorators import api_view
from rest_framework.request import Request

from apps.sjal_ranking.services import (
    DIVISIONS,
    LEGACY_DIVISIONS,
    RankingEntry,
    calculate_ranking,
)

RANKING_PERIOD = relativedelta(years=2)
CACHE_SECONDS = 60 * 15

LIMIT_PARAMETER = OpenApiParameter("limit", OpenApiTypes.INT, description="Return only the first N entries.")


def _limit(request: Request) -> int:
    try:
        return max(int(request.GET.get("limit", 0)), 0)
    except ValueError:
        return 0


def _response(request: Request, ranking: list[RankingEntry]) -> JsonResponse:
    limit = _limit(request)
    return JsonResponse({"results": ranking[:limit] if limit else ranking})


# Only public results are counted, so the response is the same for every user and safe to cache.
@cache_page(CACHE_SECONDS)
@extend_schema(parameters=[LIMIT_PARAMETER], responses=OpenApiTypes.OBJECT)
@api_view()
def ranking(request: Request, division: str) -> JsonResponse:
    """Return the SJAL ranking for a division, from results of the last two years.

    Divisions are ``y`` (men) and ``n`` (women) for each bow style: recurve (no suffix), compound (``t``),
    barebow (``v``), longbow (``lb``) and traditional (``tr``), e.g. ``yt``. An unknown division returns an
    empty list.

    Response: ``{"results": [{"athlete": {"id", "first_name", "last_name", "organization"}, "result",
    "competitions", "rank"}]}``
    """
    rules = DIVISIONS.get(division)
    if rules is None:
        return _response(request, [])
    date_end = date.today()
    return _response(request, calculate_ranking(rules, date_end - RANKING_PERIOD, date_end))


@cache_page(CACHE_SECONDS)
@extend_schema(
    parameters=[
        OpenApiParameter("date_start", OpenApiTypes.DATE, required=True),
        OpenApiParameter("date_end", OpenApiTypes.DATE, required=True),
        LIMIT_PARAMETER,
    ],
    responses=OpenApiTypes.OBJECT,
)
@api_view()
def ranking_legacy(request: Request, division: str) -> JsonResponse:
    """Return the legacy SJAL ranking for ``recurve``, ``compound`` or ``barebow`` in a date range.

    Superseded by the v2 endpoint. Returns an empty list for an unknown division or missing or invalid dates.
    """
    rules = LEGACY_DIVISIONS.get(division)
    try:
        date_start = datetime.strptime(request.GET.get("date_start", ""), "%Y-%m-%d").date()
        date_end = datetime.strptime(request.GET.get("date_end", ""), "%Y-%m-%d").date()
    except ValueError:
        return _response(request, [])
    if rules is None:
        return _response(request, [])
    return _response(request, calculate_ranking(rules, date_start, date_end))
