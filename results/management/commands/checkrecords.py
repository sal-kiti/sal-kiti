"""
Check all results for records from oldest to newest

usage: ./manage.py checkrecords
"""

from datetime import date
from typing import Any, TypeVar

from django.core.management.base import BaseCommand, CommandParser
from django.db.models import QuerySet

from results.models.results import Result, ResultPartial
from results.utils.records import check_records, check_records_partial

_ResultT = TypeVar("_ResultT", Result, ResultPartial)


class Command(BaseCommand):
    """Check results and partial results for records, from oldest to newest."""

    args = "None"
    help = "Approve records"

    # Any: the same arguments as BaseCommand.__init__().
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Set the default filters."""
        super().__init__(*args, **kwargs)
        self.verbosity = 0
        self.sports: list[str] = []
        self.competition_types: list[str] = []
        self.competition_levels: list[str] = []
        self.date: date | None = None

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "-r",
            "--results",
            action="store_true",
            dest="check_results",
            help="Check results",
        )
        parser.add_argument(
            "-p",
            "--partial",
            action="store_true",
            dest="check_partial_results",
            help="Check partial results",
        )
        parser.add_argument(
            "-s",
            "--sports",
            nargs="+",
            default=[],
            help="Checks only these sports (abbreviations)",
        )
        parser.add_argument(
            "-c",
            "--competition_types",
            nargs="+",
            default=[],
            help="Checks only these competition type (abbreviations)",
        )
        parser.add_argument(
            "-l",
            "--competition_levels",
            nargs="+",
            default=[],
            help="Checks only these competition levels (abbreviations)",
        )
        parser.add_argument(
            "-d",
            "--date",
            type=date.fromisoformat,
            default=None,
            help="Checks only results greater and equal to given date (ISO format, e.g. 2024-01-01)",
        )

    def get_queryset(self, queryset: QuerySet[_ResultT], prefix: str = "") -> QuerySet[_ResultT]:
        """Filter the queryset with the command options.

        :param prefix: lookup path from the queryset's model to the result, e.g. ``"result__"``.
        """
        q = queryset.filter(**{f"{prefix}organization__external": False})
        if self.sports:
            q = q.filter(**{f"{prefix}competition__type__sport__abbreviation__in": self.sports})
        if self.competition_types:
            q = q.filter(**{f"{prefix}competition__type__abbreviation__in": self.competition_types})
        if self.competition_levels:
            q = q.filter(**{f"{prefix}competition__level__abbreviation__in": self.competition_levels})
        if self.date:
            q = q.filter(**{f"{prefix}competition__date_start__gte": self.date})
        return q

    def check_results(self) -> None:
        """Check the results for records."""
        results = self.get_queryset(Result.objects.all())
        results = results.order_by("competition__date_start", "-result")
        for result in results:
            if self.verbosity > 1:
                self.stdout.write(f"Checking result {result}")
            created = check_records(result)
            if created and self.verbosity:
                self.stdout.write(f"Created {len(created)} record(s) for result {result}")

    def check_partial_results(self) -> None:
        """Check the partial results for records."""
        partials = self.get_queryset(ResultPartial.objects.all(), prefix="result__")
        partials = partials.order_by("result__competition__date_start", "-value")
        for partial in partials:
            if self.verbosity > 1:
                self.stdout.write(f"Checking partial result {partial}")
            created = check_records_partial(partial)
            if created and self.verbosity:
                self.stdout.write(f"Created {len(created)} record(s) for partial result {partial}")

    def handle(self, *args: Any, **options: Any) -> None:
        self.verbosity = options["verbosity"]
        check_results = options["check_results"]
        check_partial_results = options["check_partial_results"]
        self.sports = options["sports"]
        self.competition_types = options["competition_types"]
        self.competition_levels = options["competition_levels"]
        self.date = options["date"]
        if check_results:
            self.check_results()
        if check_partial_results:
            self.check_partial_results()
