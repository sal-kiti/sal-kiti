"""
Changes all birth dates to year only
usage: ./manage.py athletebirthyearonly
"""

from typing import Any

from django.core.management.base import BaseCommand

from results.models.athletes import Athlete


class Command(BaseCommand):
    """Set every athlete's date of birth to 1 January of the birth year."""

    args = "None"
    help = "Approve records"

    def handle(self, *args: Any, **options: Any) -> None:
        athletes = Athlete.objects.filter(date_of_birth__isnull=False)
        for athlete in athletes:
            if athlete.date_of_birth is not None:
                athlete.date_of_birth = athlete.date_of_birth.replace(month=1, day=1)
                athlete.save()
