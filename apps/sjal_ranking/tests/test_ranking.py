import datetime
import json
from collections.abc import Iterable
from typing import Any

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from rest_framework import status

from apps.sjal_ranking.services import RankingEntry, rank_entries
from results.models.athletes import Athlete
from results.tests.factories.athletes import AthleteFactory
from results.tests.factories.categories import CategoryFactory
from results.tests.factories.competitions import (
    CompetitionFactory,
    CompetitionTypeFactory,
)
from results.tests.factories.organizations import OrganizationFactory
from results.tests.factories.results import ResultFactory


class RankingTestCase(TestCase):
    def setUp(self) -> None:
        cache.clear()
        User.objects.create(id=1, username="log")
        self.types = {
            abbreviation: CompetitionTypeFactory.create(abbreviation=abbreviation)
            for abbreviation in ("18m", "25m", "70m", "1440")
        }
        self.athlete = AthleteFactory.create(
            gender="W", sport_id="ranked", organization=OrganizationFactory.create(name="Club")
        )

    # Any: other Result fields for ResultFactory.
    def add_results(
        self,
        competition_type: str,
        values: Iterable[int],
        athlete: Athlete | None = None,
        category: str = "N",
        days_ago: int = 0,
        **kwargs: Any,
    ) -> None:
        start = datetime.date.today() - datetime.timedelta(days=days_ago)
        for value in values:
            competition = CompetitionFactory.create(
                type=self.types[competition_type], date_start=start, date_end=start
            )
            ResultFactory.create(
                athlete=athlete or self.athlete,
                category=CategoryFactory.create(abbreviation=category),
                competition=competition,
                result=value,
                **kwargs,
            )

    # Any: the decoded JSON ranking entries.
    def get_ranking(self, division: str, query: str = "") -> list[Any]:
        cache.clear()
        response = self.client.get(reverse("sjal-ranking-v2", kwargs={"division": division}) + query)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results: list[Any] = json.loads(response.content)["results"]
        return results

    # Any: the decoded JSON ranking entries.
    def get_legacy_ranking(
        self, division: str, query: str = "?date_start=2000-01-01&date_end=2100-01-01"
    ) -> list[Any]:
        cache.clear()
        response = self.client.get(reverse("sjal-ranking", kwargs={"division": division}) + query)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results: list[Any] = json.loads(response.content)["results"]
        return results

    def test_three_indoor_and_two_70m_results_count(self) -> None:
        self.add_results("18m", [500, 500, 500, 400])
        self.add_results("70m", [600, 600, 500, 500])
        ranking = self.get_ranking("n")
        self.assertEqual(len(ranking), 1)
        self.assertEqual(ranking[0]["result"], 3200)
        self.assertEqual(ranking[0]["rank"], 1)
        self.assertEqual(ranking[0]["athlete"]["id"], self.athlete.pk)

    def test_better_of_halved_1440_and_third_70m_counts_once(self) -> None:
        self.add_results("18m", [500, 500, 500])
        self.add_results("70m", [600, 600, 500])
        self.add_results("1440", [1300, 1200])
        ranking = self.get_ranking("n")
        self.assertEqual(ranking[0]["result"], 3350)
        self.assertEqual(ranking[0]["competitions"], 6)

    def test_compound_ignores_1440_and_counts_three_70m_results(self) -> None:
        self.add_results("70m", [600, 500, 400, 300], category="NT")
        self.add_results("1440", [1400], category="NT")
        self.assertEqual(self.get_ranking("nt")[0]["result"], 1500)

    def test_men_and_women_are_ranked_separately(self) -> None:
        self.add_results("18m", [500])
        self.add_results("18m", [400], athlete=AthleteFactory.create(gender="M", sport_id="man"), category="Y")
        self.assertEqual([entry["result"] for entry in self.get_ranking("n")], [500])
        self.assertEqual([entry["result"] for entry in self.get_ranking("y")], [400])

    def test_excludes_non_public_old_and_external_results(self) -> None:
        self.add_results("18m", [300], public=False)
        self.add_results("18m", [400], days_ago=800)
        external = AthleteFactory.create(
            gender="W", organization=OrganizationFactory.create(name="External club", external=True)
        )
        self.add_results("18m", [500], athlete=external)
        self.assertEqual(self.get_ranking("n"), [])

    def test_athletes_with_the_same_name_are_ranked_separately(self) -> None:
        organization = OrganizationFactory.create()
        namesakes = [
            Athlete.objects.create(first_name="Anna", last_name="Virtanen", gender="W", organization=organization)
            for _ in range(2)
        ]
        self.add_results("18m", [600], athlete=namesakes[0])
        self.add_results("18m", [500], athlete=namesakes[1])
        self.add_results("18m", [400], athlete=namesakes[0])
        ranking = self.get_ranking("n")
        self.assertEqual(
            [(entry["athlete"]["id"], entry["result"]) for entry in ranking],
            [
                (namesakes[0].pk, 1000),
                (namesakes[1].pk, 500),
            ],
        )

    def test_limit(self) -> None:
        for number in range(3):
            self.add_results("18m", [500], athlete=AthleteFactory.create(gender="W", sport_id=f"limit-{number}"))
        self.assertEqual(len(self.get_ranking("n", "?limit=2")), 2)
        self.assertEqual(len(self.get_ranking("n", "?limit=-1")), 3)
        self.assertEqual(len(self.get_ranking("n", "?limit=x")), 3)

    def test_invalid_division_returns_empty_list(self) -> None:
        self.add_results("18m", [500])
        self.assertEqual(self.get_ranking("invalid"), [])

    def test_legacy_ranking(self) -> None:
        self.add_results("18m", [500, 500, 500])
        self.add_results("70m", [600, 600, 500])
        self.add_results("1440", [1300])
        self.assertEqual(self.get_legacy_ranking("recurve")[0]["result"], 3350)

    def test_legacy_ranking_without_dates_returns_empty_list(self) -> None:
        self.add_results("70m", [600], category="YT")
        self.assertEqual(self.get_legacy_ranking("compound", query=""), [])
        self.assertEqual(self.get_legacy_ranking("compound", query="?date_start=x&date_end=2100-01-01"), [])

    def test_legacy_ranking_invalid_division_returns_empty_list(self) -> None:
        self.add_results("18m", [500])
        self.assertEqual(self.get_legacy_ranking("invalid"), [])


class RankEntriesTestCase(SimpleTestCase):
    def test_equal_results_share_rank(self) -> None:
        entries: list[RankingEntry] = [{"result": value} for value in (10, 30, 20, 30, 10)]
        self.assertEqual(
            [(entry["result"], entry["rank"]) for entry in rank_entries(entries)],
            [(30, 1), (30, 1), (20, 3), (10, 4), (10, 4)],
        )
