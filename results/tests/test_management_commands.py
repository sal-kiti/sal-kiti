import tempfile
from datetime import date, timedelta
from io import StringIO
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management import CommandError, call_command
from django.test import TestCase

from results.models.athletes import Athlete
from results.models.competitions import Competition
from results.models.events import Event
from results.models.records import RecordLevel
from results.models.results import Result
from results.tests.factories.organizations import OrganizationFactory
from results.tests.factories.results import ResultFactory, ResultPartialFactory


class CreateEvent(TestCase):
    def test_command_output(self) -> None:
        self.user = User.objects.create(username="logger")
        call_command("createevent", "5", base_data=True, verbosity=0)
        self.assertEqual(Result.objects.count(), 36)
        self.assertEqual(Competition.objects.count(), 9)


class Approve(TestCase):
    def test_approve_rejects_removed_requirements_option(self) -> None:
        with self.assertRaises(CommandError):
            call_command("approve", "-r", result=True, verbosity=0)

    def test_approve_no_objects_within_date_limit(self) -> None:
        self.user = User.objects.create(username="logger")
        ResultFactory.create(approved=False, competition__locked=False, competition__event__locked=False)
        call_command("approve", days=1, result=True, record=True, event=True, competition=True, verbosity=0)
        self.assertEqual(Result.objects.filter(approved=False).count(), 1)
        self.assertEqual(Event.objects.filter(locked=False).count(), 1)
        self.assertEqual(Competition.objects.filter(locked=False).count(), 1)

    def test_approve_objects_within_date_limit(self) -> None:
        self.user = User.objects.create(username="logger")
        result = ResultFactory.create(approved=False, competition__locked=False, competition__event__locked=False)
        call_command("approve", days=0, result=True, record=True, event=True, competition=True, verbosity=0)
        self.assertEqual(Result.objects.filter(approved=False).count(), 0)
        self.assertEqual(Event.objects.filter(locked=False).count(), 1)
        self.assertEqual(Competition.objects.filter(locked=False).count(), 1)
        result.competition.date_end = result.competition.date_start
        result.competition.save()
        event = result.competition.event
        if event is None:
            self.fail("ResultFactory should create an event.")
        event.date_end = event.date_start
        event.save()
        call_command("approve", days=0, result=True, record=True, event=True, competition=True, verbosity=0)
        self.assertEqual(Event.objects.filter(locked=False).count(), 0)
        self.assertEqual(Competition.objects.filter(locked=False).count(), 0)

    def test_approve_unpublished_result(self) -> None:
        self.user = User.objects.create(username="logger")
        result = ResultFactory.create(
            approved=False, public=False, competition__locked=False, competition__event__locked=False
        )
        call_command("approve", days=0, result=True, verbosity=0)
        self.assertEqual(Result.objects.filter(approved=False).count(), 1)
        result.public = True
        result.save()
        call_command("approve", days=0, result=True, verbosity=0)
        self.assertEqual(Result.objects.filter(approved=False).count(), 0)

    def test_approve_checks_requirements_for_athlete_without_organization(self) -> None:
        User.objects.create(username="logger")
        result = ResultFactory.create(approved=False, athlete__organization=None)
        result.competition.type.requirements = "licence"
        result.competition.type.save()
        call_command("approve", days=0, result=True, verbosity=0)
        self.assertFalse(Result.objects.get(pk=result.pk).approved)


class TestRecordCheck(TestCase):
    def test_record_check_script(self) -> None:
        User.objects.create(username="logger")
        out = StringIO()
        result = ResultFactory.create()
        ResultPartialFactory.create(result=result)
        record_level = RecordLevel.objects.create(
            name="TEST", abbreviation="TEST", base=True, decimals=True, team=True
        )
        record_level_2 = RecordLevel.objects.create(
            name="TEST2", abbreviation="TEST2", base=True, decimals=True, team=True
        )
        record_level_partial = RecordLevel.objects.create(
            name="PARTIAL", abbreviation="PARTIAL", base=False, decimals=True, partial=True
        )
        record_level.types.add(result.competition.type)
        record_level_2.types.add(result.competition.type)
        record_level_partial.types.add(result.competition.type)
        record_level.levels.add(result.competition.level)
        record_level_2.levels.add(result.competition.level)
        record_level_partial.levels.add(result.competition.level)
        call_command("checkrecords", results=True, partial=True, stdout=out)
        self.assertIn(f"Created 2 record(s) for result {result.competition.date_start.isoformat()}", out.getvalue())
        self.assertIn("Created 1 record(s) for partial result", out.getvalue())
        out = StringIO()
        call_command(
            "checkrecords",
            results=True,
            date=result.competition.date_start.isoformat(),
            competition_levels=[result.competition.level.abbreviation],
            competition_types=[result.competition.type.abbreviation],
            stdout=out,
        )
        self.assertIn("Created 2 record(s) for result", out.getvalue())
        self.assertNotIn("Created 1 record(s) for partial result", out.getvalue())
        out = StringIO()
        call_command(
            "checkrecords",
            results=True,
            date=(result.competition.date_start + timedelta(days=1)).isoformat(),
            stdout=out,
        )
        self.assertEqual("", out.getvalue())
        out = StringIO()
        call_command(
            "checkrecords",
            results=True,
            sports=["invalid"],
            stdout=out,
        )
        self.assertEqual("", out.getvalue())


class ImportAthletes(TestCase):
    def setUp(self) -> None:
        User.objects.create(username="logger")
        self.club = OrganizationFactory.create(name="Club")
        self.other_club = OrganizationFactory.create(name="Other club")
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "athletes.csv"

    def _import(self, rows: list[str]) -> None:
        self.path.write_text("\n".join(["# sport_id,last_name,first_name,date_of_birth,gender,organization", *rows]))
        call_command("importathletes", i=str(self.path), verbosity=0)

    def test_creates_and_updates_athletes(self) -> None:
        self._import(
            [
                f"1001,Virtanen,Aino,2000-01-02,W,{self.club.pk}",
                f"1001,Virtanen,Aino,2000-01-02,W,{self.other_club.pk}",
                "1002,Korhonen,Eino,1990-05-06,M,unknown",
            ]
        )
        athlete = Athlete.objects.get(sport_id="1001")
        self.assertEqual((athlete.first_name, athlete.last_name), ("Aino", "Virtanen"))
        self.assertEqual(athlete.date_of_birth, date(2000, 1, 2))
        self.assertEqual(athlete.organization, self.club)
        self.assertEqual(list(athlete.additional_organizations.all()), [self.other_club])
        self.assertFalse(Athlete.objects.filter(sport_id="1002").exists())

    def test_updates_existing_athlete_in_a_new_import(self) -> None:
        self._import([f"1001,Virtanen,Aino,2000-01-02,W,{self.club.pk}"])
        self._import([f"1001,Virtanen-Koski,Aino,2000-01-03,W,{self.other_club.pk}"])
        athlete = Athlete.objects.get(sport_id="1001")
        self.assertEqual(athlete.last_name, "Virtanen-Koski")
        self.assertEqual(athlete.date_of_birth, date(2000, 1, 3))
        self.assertEqual(athlete.organization, self.other_club)
