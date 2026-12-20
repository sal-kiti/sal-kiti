"""
Approve or lock objects from the database
"""

import logging
from collections.abc import Iterable
from datetime import datetime
from typing import Any

from dateutil.relativedelta import relativedelta
from django.core.management.base import BaseCommand, CommandParser
from django.utils import timezone

from results.models.athletes import Athlete
from results.models.competitions import Competition
from results.models.events import Event
from results.models.records import Record
from results.models.results import Result
from results.utils.requirements import get_missing_requirement

logger = logging.getLogger(__name__)


def _check_requirements(result: Result) -> bool:
    """Return whether the result's athletes meet the competition's requirements."""
    athletes: Iterable[Athlete] = [result.athlete] if result.athlete else result.team_members.all()
    return get_missing_requirement(result.competition, athletes) is None


class Command(BaseCommand):
    """Approve results and records, and lock events and competitions, that haven't changed for a while."""

    list_only = False
    check_requirements = False
    verbosity = 0

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "-d", type=int, action="store", dest="days", help="Date limit for approval or locking, default 30."
        )
        parser.add_argument(
            "--result",
            action="store_true",
            dest="approve_results",
            help="Approve results which have not been modified during date limit",
        )
        parser.add_argument(
            "--record",
            action="store_true",
            dest="approve_records",
            help="Approve records which have not been modified during date limit",
        )
        parser.add_argument(
            "--event",
            action="store_true",
            dest="lock_events",
            help="Lock past events which have not been modified during date limit",
        )
        parser.add_argument(
            "--competition",
            action="store_true",
            dest="lock_competitions",
            help="Lock past competitions which have not been modified during date limit",
        )
        parser.add_argument(
            "-r",
            action="store_true",
            dest="check_requirements",
            help="Check competition type and level requirements for result approval",
        )
        parser.add_argument("-l", action="store_true", dest="list_only", help="List only, do not approve")

    def output(self, text: str) -> None:
        """Write the message to stdout and the log, or only to stdout in list-only mode."""
        if self.list_only:
            self.stdout.write("(List only) " + text)
        else:
            if self.verbosity:
                self.stdout.write(text)
            logger.info(text)

    def approve_results(self, date_limit: datetime) -> None:
        """Approve public results which have not been modified during date limits"""
        for result in Result.objects.filter(updated_at__lt=date_limit, approved=False, public=True):
            if _check_requirements(result):
                result.approved = True
                self.output(f"Result approved: {result}")
                if not self.list_only:
                    result.save()
            else:
                self.output(f"Requirements not met: {result}")

    def approve_records(self, date_limit: datetime) -> None:
        """Approve records which have not been modified during date limits"""
        for record in Record.objects.filter(updated_at__lt=date_limit, approved=False):
            record.approved = True
            self.output(f"Record approved: {record}")
            if not self.list_only:
                record.save()

    def lock_competitions(self, date_limit: datetime) -> None:
        """Lock past competitions which have not been modified during date limit"""
        for competition in Competition.objects.filter(
            date_end__lte=date_limit, updated_at__lt=date_limit, locked=False
        ):
            if (
                Result.objects.filter(competition=competition, updated_at__lt=date_limit)
                .exclude(approved=True)
                .count()
                == 0
            ):
                competition.locked = True
                self.output(f"Competition locked: {competition}")
                if not self.list_only:
                    competition.save()

    def lock_events(self, date_limit: datetime) -> None:
        """Lock past events which have not been modified during date limit"""
        for event in Event.objects.filter(date_end__lte=date_limit, updated_at__lt=date_limit, locked=False):
            if Competition.objects.filter(event=event, updated_at__lt=date_limit).exclude(locked=True).count() == 0:
                event.locked = True
                self.output(f"Event locked: {event}")
                if not self.list_only:
                    event.save()

    def handle(self, *args: Any, **options: Any) -> None:
        days = options["days"]
        approve_results = options["approve_results"]
        approve_records = options["approve_records"]
        lock_competitions = options["lock_competitions"]
        lock_events = options["lock_events"]
        self.verbosity = options["verbosity"]
        self.list_only = options["list_only"]
        # Set date range to one year if not given
        if days is None:
            days = 30
        if days >= 0:
            date_limit = timezone.now() - relativedelta(days=days)
            if approve_results:
                self.approve_results(date_limit)
            if approve_records:
                self.approve_records(date_limit)
            if lock_competitions:
                self.lock_competitions(date_limit)
            if lock_events:
                self.lock_events(date_limit)
        else:
            self.stderr.write("Error: -d must be positive")
