import datetime
from collections.abc import Iterable
from typing import Any

from django.contrib.auth.models import AnonymousUser, Group, User
from django.core.management import call_command
from django.urls import reverse
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated
from rest_framework.serializers import BaseSerializer
from rest_framework.test import APIRequestFactory, APITestCase

from apps.divari.models import (
    Competition,
    Result,
    Season,
    SeasonResult,
    Team,
    TeamResult,
)
from apps.divari.serializers import CompetitionSerializer, ResultSerializer
from apps.divari.utils import calculate_season_results, calculate_team_results
from results.tests.factories.organizations import OrganizationFactory

TODAY = datetime.date.today()


# Any: other Season fields.
def create_season(year: int | None = None, **kwargs: Any) -> Season:
    if year is None:
        return Season.objects.create(
            name="Current",
            date_start=TODAY - datetime.timedelta(days=60),
            date_end=TODAY + datetime.timedelta(days=60),
            **kwargs,
        )
    return Season.objects.create(
        name=str(year), date_start=datetime.date(year, 9, 1), date_end=datetime.date(year + 1, 4, 30), **kwargs
    )


def add_results(competition: Competition, bow_type: str, values: Iterable[int]) -> None:
    for number, value in enumerate(values):
        Result.objects.create(competition=competition, bow_type=bow_type, athlete=f"Archer {number}", result=value)


class DivariTestCase(APITestCase):
    def setUp(self) -> None:
        User.objects.create(id=1, username="log")
        club_group = Group.objects.create(name="Club")
        other_group = Group.objects.create(name="Other")
        self.organization = OrganizationFactory.create(name="Club", group=club_group)
        self.other_organization = OrganizationFactory.create(name="Other", group=other_group)
        self.member = User.objects.create(username="member")
        self.member.groups.add(club_group)
        self.outsider = User.objects.create(username="outsider")
        self.outsider.groups.add(other_group)
        self.staff = User.objects.create(username="staff", is_staff=True)


class CompetitionApiTestCase(DivariTestCase):
    url = "/api/divari/competitions/"

    def setUp(self) -> None:
        super().setUp()
        create_season()
        self.competition = Competition.objects.create(organization=self.organization, date=TODAY)

    def test_anyone_can_list(self) -> None:
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_anonymous_cannot_create(self) -> None:
        response = self.client.post(self.url, {"organization": "Club", "date": TODAY})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_member_can_create(self) -> None:
        self.client.force_authenticate(self.member)
        response = self.client.post(self.url, {"organization": "Club", "date": TODAY})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_outsider_cannot_create(self) -> None:
        self.client.force_authenticate(self.outsider)
        response = self.client.post(self.url, {"organization": "Club", "date": TODAY})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_rules(self) -> None:
        self.client.force_authenticate(self.member)
        month_ago = TODAY - datetime.timedelta(days=40)
        Season.objects.update(date_start=TODAY - datetime.timedelta(days=400))
        for date, message in [
            (TODAY + datetime.timedelta(days=1), "future"),
            (month_ago, "more than one month in past"),
            (TODAY - datetime.timedelta(days=500), "no Divari season"),
        ]:
            with self.subTest(message=message):
                response = self.client.post(self.url, {"organization": "Club", "date": date})
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn(message, str(response.data))

    def test_at_most_two_competitions_per_month(self) -> None:
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.post(self.url, {"organization": "Club", "date": TODAY}).status_code, 201)
        response = self.client.post(self.url, {"organization": "Club", "date": TODAY})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("already two competitions", str(response.data))

    def test_member_can_delete(self) -> None:
        self.client.force_authenticate(self.member)
        response = self.client.delete(f"{self.url}{self.competition.pk}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_outsider_cannot_delete(self) -> None:
        self.client.force_authenticate(self.outsider)
        response = self.client.delete(f"{self.url}{self.competition.pk}/")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Competition.objects.filter(pk=self.competition.pk).exists())

    def test_staff_can_delete(self) -> None:
        self.client.force_authenticate(self.staff)
        response = self.client.delete(f"{self.url}{self.competition.pk}/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class ResultApiTestCase(DivariTestCase):
    url = "/api/divari/results/"

    def setUp(self) -> None:
        super().setUp()
        create_season()
        self.competition = Competition.objects.create(organization=self.organization, date=TODAY)
        self.result = Result.objects.create(competition=self.competition, athlete="Archer", result=500)
        self.data = {
            "competition": self.competition.pk,
            "bow_type": "recurve",
            "target_type": "40",
            "athlete": "New",
            "result": 400,
        }

    def test_member_can_create_update_and_delete(self) -> None:
        self.client.force_authenticate(self.member)
        response = self.client.post(self.url, self.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        response = self.client.patch(f"{self.url}{self.result.pk}/", {"competition": self.competition.pk, "result": 1})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.delete(f"{self.url}{self.result.pk}/").status_code, status.HTTP_204_NO_CONTENT)

    def test_outsider_cannot_create(self) -> None:
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.post(self.url, self.data).status_code, status.HTTP_403_FORBIDDEN)

    def test_outsider_cannot_update_or_delete(self) -> None:
        self.client.force_authenticate(self.outsider)
        response = self.client.patch(f"{self.url}{self.result.pk}/", {"competition": self.competition.pk, "result": 1})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(self.client.delete(f"{self.url}{self.result.pk}/").status_code, status.HTTP_403_FORBIDDEN)
        self.result.refresh_from_db()
        self.assertEqual(self.result.result, 500)

    def test_invalid_result_value(self) -> None:
        self.client.force_authenticate(self.member)
        response = self.client.post(self.url, {**self.data, "result": 721})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class SerializerAuthenticationTestCase(DivariTestCase):
    def _assert_not_authenticated(self, serializer_class: type[BaseSerializer[Any]], data: dict[str, Any]) -> None:
        request = APIRequestFactory().post("/api/divari/")
        request.user = AnonymousUser()
        serializer = serializer_class(data=data, context={"request": request})
        with self.assertRaises(NotAuthenticated):
            serializer.is_valid()

    def test_competition_serializer_with_anonymous_user(self) -> None:
        self._assert_not_authenticated(CompetitionSerializer, {"organization": "Club", "date": TODAY})

    def test_result_serializer_with_anonymous_user(self) -> None:
        competition = Competition.objects.create(organization=self.organization, date=TODAY)
        data = {
            "competition": competition.pk,
            "athlete": "Archer",
            "bow_type": "recurve",
            "target_type": "40",
            "result": 500,
        }
        self._assert_not_authenticated(ResultSerializer, data)


class StaffOnlyApiTestCase(DivariTestCase):
    def test_only_staff_can_create_seasons(self) -> None:
        data = {"name": "New", "date_start": "2030-09-01", "date_end": "2031-04-30"}
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.post("/api/divari/seasons/", data).status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.post("/api/divari/seasons/", data).status_code, status.HTTP_201_CREATED)


class CalculateSeasonApiTestCase(DivariTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.season = create_season()
        competition = Competition.objects.create(organization=self.organization, date=TODAY)
        add_results(competition, "recurve", [500, 400, 300])

    def test_anonymous_and_regular_users_cannot_calculate(self) -> None:
        url = reverse("divari-calculate")
        self.assertEqual(self.client.post(url, {"season": self.season.pk}).status_code, status.HTTP_401_UNAUTHORIZED)
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.post(url, {"season": self.season.pk}).status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(SeasonResult.objects.exists())

    def test_staff_can_calculate(self) -> None:
        self.client.force_authenticate(self.staff)
        response = self.client.post(reverse("divari-calculate"), {"season": self.season.pk})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(SeasonResult.objects.get().result, 1200)

    def test_path_without_trailing_slash_still_works(self) -> None:
        self.client.force_authenticate(self.staff)
        response = self.client.post("/api/divari/calculate", {"season": self.season.pk})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_invalid_season(self) -> None:
        self.client.force_authenticate(self.staff)
        for data in [{}, {"season": "x"}, {"season": 999}]:
            response = self.client.post(reverse("divari-calculate"), data)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, data)

    def test_invalid_json_body(self) -> None:
        self.client.force_authenticate(self.staff)
        for data in [[self.season.pk], {"season": None}, {"season": [self.season.pk]}]:
            response = self.client.post(reverse("divari-calculate"), data, format="json")
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, data)


class CalculationTestCase(DivariTestCase):
    def test_results_form_teams_best_first_and_leftovers_do_not_count(self) -> None:
        season = create_season(2022, start_level_recurve=2)
        competition = Competition.objects.create(organization=self.organization, date=datetime.date(2022, 10, 1))
        add_results(competition, "recurve", [100, 600, 500, 400, 300, 200, 50])
        calculate_team_results(competition, season)
        team_results = TeamResult.objects.order_by("team__number")
        self.assertEqual([(r.team.number, r.result) for r in team_results], [(1, 1500), (2, 600)])
        self.assertEqual({team.division for team in Team.objects.all()}, {2})

    def test_junior_teams_have_two_archers_from_2023(self) -> None:
        for year, expected in [(2022, [1500]), (2023, [1100, 700])]:
            with self.subTest(year=year):
                season = create_season(year)
                competition = Competition.objects.create(
                    organization=self.organization, date=datetime.date(year, 10, 1)
                )
                add_results(competition, "junrecurve", [600, 500, 400, 300])
                calculate_team_results(competition, season)
                results = TeamResult.objects.filter(competition=competition).order_by("team__number")
                self.assertEqual([r.result for r in results], expected)

    def test_existing_team_is_reused(self) -> None:
        season = create_season(2022)
        team = Team.objects.create(
            season=season, organization=self.organization, bow_type="recurve", number=1, division=4
        )
        competition = Competition.objects.create(organization=self.organization, date=datetime.date(2022, 10, 1))
        add_results(competition, "recurve", [300, 300, 300])
        calculate_team_results(competition, season)
        self.assertEqual(TeamResult.objects.get().team, team)
        self.assertEqual(Team.objects.count(), 1)

    def test_season_result_sums_best_team_results_and_recalculation_replaces_results(self) -> None:
        season = create_season(2022, result_count=2)
        for day, values in [(1, [300, 300, 300]), (2, [200, 200, 200]), (3, [100, 100, 100])]:
            competition = Competition.objects.create(organization=self.organization, date=datetime.date(2022, 10, day))
            add_results(competition, "recurve", values)
        outside = Competition.objects.create(organization=self.organization, date=datetime.date(2023, 6, 1))
        add_results(outside, "recurve", [700, 700, 700])
        calculate_season_results(season)
        calculate_season_results(season)
        self.assertEqual(TeamResult.objects.count(), 3)
        self.assertEqual(SeasonResult.objects.get().result, 1500)

    def test_management_command(self) -> None:
        season = create_season(2022)
        competition = Competition.objects.create(organization=self.organization, date=datetime.date(2022, 10, 1))
        add_results(competition, "compound", [700, 700, 700])
        call_command("divaricalculation", "--date", "2021-01-01")
        self.assertFalse(SeasonResult.objects.exists())
        call_command("divaricalculation", "--date", "2022-12-31")
        self.assertEqual(SeasonResult.objects.get(team__season=season).result, 2100)


class CopyTeamsSignalTestCase(DivariTestCase):
    def test_teams_are_not_copied_when_a_season_is_updated(self) -> None:
        previous = create_season(2022, result_count=0)
        Team.objects.create(season=previous, organization=self.organization, bow_type="recurve", number=1, division=3)
        season = create_season(2023)
        Team.objects.filter(season=season).delete()
        season.save()
        self.assertFalse(Team.objects.filter(season=season).exists())

    def test_first_season_has_no_teams_to_copy(self) -> None:
        season = create_season(2022)
        self.assertFalse(Team.objects.filter(season=season).exists())

    def test_teams_with_enough_results_are_copied_to_the_next_season(self) -> None:
        previous = create_season(2022, result_count=2)
        active = Team.objects.create(
            season=previous, organization=self.organization, bow_type="recurve", number=1, division=3
        )
        inactive = Team.objects.create(
            season=previous, organization=self.organization, bow_type="barebow", number=1, division=1
        )
        for day in (1, 2):
            competition = Competition.objects.create(organization=self.organization, date=datetime.date(2022, 10, day))
            TeamResult.objects.create(competition=competition, team=active, result=100)
        TeamResult.objects.create(competition=competition, team=inactive, result=100)
        season = create_season(2023)
        copied = Team.objects.get(season=season)
        self.assertEqual((copied.bow_type, copied.number, copied.division), ("recurve", 1, 3))


class AdminTestCase(DivariTestCase):
    def test_changelist_search(self) -> None:
        superuser = User.objects.create(username="admin", is_staff=True, is_superuser=True)
        self.client.force_login(superuser)
        for model in ("competition", "season", "team", "result"):
            with self.subTest(model=model):
                response = self.client.get(f"/admin/divari/{model}/", {"q": "Club"})
                self.assertEqual(response.status_code, status.HTTP_200_OK)
