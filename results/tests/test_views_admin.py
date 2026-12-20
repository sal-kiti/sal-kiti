from django.contrib.auth.models import User
from django.test import Client, TestCase

from results.tests.factories.athletes import AthleteFactory
from results.tests.factories.competitions import CompetitionFactory
from results.tests.factories.events import EventFactory
from results.tests.factories.results import ResultFactory, ResultPartialFactory


class AdminViewTestCase(TestCase):
    def setUp(self) -> None:
        self.user = User.objects.create(username="tester", is_staff=True, is_superuser=True)
        self.url = "/admin/results/"
        self.client = Client()
        self.client.force_login(self.user)

    def test_admin_endpoints(self) -> None:
        endpoints = [
            "area/",
            "athleteinformation/",
            "athlete/",
            "category/",
            "categoryforcompetitiontype/",
            "competition/",
            "competitionlayout/",
            "competitionlevel/",
            "competitionresulttype/",
            "competitiontype/",
            "division/",
            "event/",
            "organization/",
            "record/",
            "recordlevel/",
            "result/",
            "resultpartial/",
            "sport/",
            "statisticslink/",
        ]
        for endpoint in endpoints:
            response = self.client.get(f"{self.url}{endpoint}")
            self.assertEqual(response.status_code, 200)

    def test_admin_views_athlete(self) -> None:
        obj = AthleteFactory.create()
        if obj.organization is None:
            self.fail("AthleteFactory should create an organization.")
        with self.assertNumQueries(7):
            response = self.client.get(f"{self.url}athlete/")
        self.assertIn(obj.first_name, response.content.decode("utf-8"))
        self.assertIn(obj.organization.name, response.content.decode("utf-8"))

    def test_admin_views_competition(self) -> None:
        obj = CompetitionFactory.create()
        if obj.organization is None:
            self.fail("CompetitionFactory should create an organization.")
        with self.assertNumQueries(12):
            response = self.client.get(f"{self.url}competition/")
        self.assertIn(obj.name, response.content.decode("utf-8"))
        self.assertIn(obj.organization.abbreviation, response.content.decode("utf-8"))
        for _ in range(1, 10):
            CompetitionFactory.create()
        with self.assertNumQueries(12):
            self.client.get(f"{self.url}competition/")

    def test_admin_views_event(self) -> None:
        obj = EventFactory.create()
        with self.assertNumQueries(5):
            response = self.client.get(f"{self.url}event/")
        self.assertIn(obj.name, response.content.decode("utf-8"))

    def test_admin_views_result(self) -> None:
        obj = ResultFactory.create()
        with self.assertNumQueries(6):
            response = self.client.get(f"{self.url}result/")
        self.assertIn(obj.competition.name, response.content.decode("utf-8"))
        self.assertIn(obj.first_name, response.content.decode("utf-8"))

    def test_admin_views_result_partial(self) -> None:
        obj = ResultPartialFactory.create()
        with self.assertNumQueries(11):
            response = self.client.get(f"{self.url}resultpartial/")
        self.assertIn(str(obj.result.id), response.content.decode("utf-8"))
        self.assertIn(obj.result.competition.type.abbreviation, response.content.decode("utf-8"))
        for _ in range(1, 10):
            ResultPartialFactory.create()
        with self.assertNumQueries(11):
            self.client.get(f"{self.url}resultpartial/")
