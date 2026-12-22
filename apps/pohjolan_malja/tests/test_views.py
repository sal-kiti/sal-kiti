import json
import logging
from datetime import date

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from rest_framework import status

from results.models.competitions import CompetitionLevel
from results.tests.factories.competitions import CompetitionFactory
from results.tests.factories.organizations import OrganizationFactory
from results.tests.factories.results import ResultFactory


class PohjolanMaljaTestCase(TestCase):
    def setUp(self) -> None:
        self.url = reverse("sal-pohjolan-malja", kwargs={"year": date.today().year})
        self.logger = logging.getLogger("django.request")
        self.previous_level = self.logger.getEffectiveLevel()
        self.logger.setLevel(logging.ERROR)

    def tearDown(self) -> None:
        self.logger.setLevel(self.previous_level)

    def test_pohjolanmalja_access_object_without_user(self) -> None:
        response = self.client.get(self.url, follow=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_pohjolanmalja_access_object_with_normal_user(self) -> None:
        user = User.objects.create(username="tester", first_name="Testname")
        self.client.force_login(user)
        response = self.client.get(self.url, follow=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_pohjolanmalja_access_object_with_staff(self) -> None:
        level = CompetitionLevel.objects.create(name="SM", abbreviation="SM")
        org1 = OrganizationFactory.create(abbreviation="A", name="AN")
        org2 = OrganizationFactory.create(abbreviation="B", name="BN")
        competition = CompetitionFactory.create(level=level)
        ResultFactory.create(organization=org1, competition=competition, position=1)
        ResultFactory.create(organization=org1, competition=competition, position=2)
        ResultFactory.create(organization=org2, competition=competition, position=2)
        result3 = ResultFactory.create(organization=org2, competition=competition, position=3)
        ResultFactory.create(organization=org2, competition=competition, position=4)
        ResultFactory.create(organization=org1, competition=competition, position=5)
        ResultFactory.create(organization=org1, competition=competition, position=6)
        ResultFactory.create(organization=org1, competition=competition, position=7)
        ResultFactory.create(organization=org1, competition=competition, position=8)
        ResultFactory.create(organization=org2, competition=competition, position=9)
        ResultFactory.create(organization=org1, competition=competition, position=10)
        user = User.objects.create(username="superuser", is_staff=True)
        self.client.force_login(user)
        response = self.client.get(self.url, follow=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = [
            {"organization": {"id": 1, "name": "AN", "abbreviation": "A"}, "value": 25},
            {"organization": {"id": 2, "name": "BN", "abbreviation": "B"}, "value": 18},
        ]
        self.assertEqual(json.dumps({"results": data}), response.content.decode())
        org3 = OrganizationFactory.create(abbreviation="C", name="CN", external=True)
        ResultFactory.create(organization=org3, competition=competition, position=1)
        response = self.client.get(self.url, follow=True)
        # No change as org3 is tied to non-external organization
        self.assertEqual(json.dumps({"results": data}), response.content.decode())
        result3.organization = org3
        result3.save()
        response = self.client.get(self.url, follow=True)
        data = [
            {"organization": {"id": 1, "name": "AN", "abbreviation": "A"}, "value": 29},
            {"organization": {"id": 2, "name": "BN", "abbreviation": "B"}, "value": 14},
        ]
        # Org2 loses third place and places 4-9 are increased by 1 (+4 to org1, -5+1 to org2)
        self.assertEqual(json.dumps({"results": data}), response.content.decode())

    def test_pohjolanmalja_result_without_organization_counts_as_external(self) -> None:
        level = CompetitionLevel.objects.create(name="SM", abbreviation="SM")
        org1 = OrganizationFactory.create(abbreviation="A", name="AN")
        competition = CompetitionFactory.create(level=level)
        ResultFactory.create(organization=None, competition=competition, position=1)
        ResultFactory.create(organization=org1, competition=competition, position=2)
        user = User.objects.create(username="staff", is_staff=True)
        self.client.force_login(user)
        response = self.client.get(self.url, follow=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Like an external organization's result, the first place moves the points cut-off down by one
        data = [{"organization": {"id": org1.id, "name": "AN", "abbreviation": "A"}, "value": 8}]
        self.assertEqual(json.dumps({"results": data}), response.content.decode())
