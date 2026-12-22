"""Group result lists by athlete."""

from django.db.models import F, QuerySet, Sum, Window
from django.db.models.expressions import RowRange
from django.db.models.functions import RowNumber

from results.models.results import Result


def sum_best_results_by_athlete(queryset: QuerySet[Result], count: int) -> QuerySet[Result]:
    """Return each athlete's best result, annotated with ``group_result``: the sum of their ``count`` best results.

    Results are ordered by ``group_result``, highest first. Results without an athlete are left out.

    :param count: number of best results to sum, at least 1.
    """
    best_first = [F("result").desc(nulls_last=True), F("pk").asc()]
    athlete = [F("athlete")]
    return (
        queryset.filter(athlete__isnull=False)
        .annotate(
            rank=Window(RowNumber(), partition_by=athlete, order_by=best_first),
            # The frame starts at the current row, so the athlete's best result (rank 1) sums the best `count`.
            group_result=Window(
                Sum("result"), partition_by=athlete, order_by=best_first, frame=RowRange(start=0, end=count - 1)
            ),
        )
        .filter(rank=1)
        .order_by("-group_result", "pk")
    )
