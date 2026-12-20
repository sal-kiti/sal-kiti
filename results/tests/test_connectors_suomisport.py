import datetime
from unittest.mock import MagicMock, create_autospec, patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from requests_oauthlib import OAuth2Session

from results.connectors.suomisport import Suomisport
from results.models.athletes import Athlete
from results.tests.factories.athletes import AthleteFactory
from results.tests.factories.categories import SportFactory
from results.tests.factories.organizations import OrganizationFactory
from results.tests.utils import require


class FakeResponse:
    """Suomisport API response for the requested URL."""

    def __init__(self, url: str) -> None:
        self.url = url

    def json(self) -> dict[str, object]:
        today = datetime.date.today().isoformat()
        if self.url.startswith("sport"):
            return {
                "content": [
                    {
                        "id": 1,
                        "name": "Sport A",
                    },
                    {
                        "id": 2,
                        "name": "Sport B",
                    },
                ]
            }
        if self.url.startswith("licence"):
            return {
                "content": [
                    {
                        "id": 5,
                        "type": "Competition",
                        "usageEndTime": "2020-01-01",
                        "usageStartTime": "2020-01-01",
                        "licencePeriodId": 1,
                    },
                    {
                        "id": 5,
                        "type": "Competition",
                        "usageEndTime": today,
                        "usageStartTime": today,
                        "licencePeriodId": 2,
                    },
                ]
            }
        if self.url.startswith("user-lic"):
            if "page=0" in self.url:
                return {
                    "content": [
                        {
                            "id": 1,
                            "licenceOrganizationSportId": 1,
                            "usagePeriodEnd": today,
                            "usagePeriodStart": today,
                            "name": "Competition licence",
                            "modificationTime": "2020-01-01T12:00:01.123Z",
                            "user": {
                                "birthDate": "1990-03-01",
                                "firstName": "MattiAB",
                                "gender": "Male",
                                "lastName": "Meikäläinen",
                                "sportId": 123456789,
                            },
                        }
                    ],
                    "pageable": {"page": 0, "size": 1, "total": 2},
                }
            else:
                return {
                    "content": [
                        {
                            "id": 2,
                            "licenceOrganizationSportId": 1,
                            "usagePeriodEnd": today,
                            "usagePeriodStart": today,
                            "name": "Competition licence",
                            "modificationTime": "2020-01-01T12:00:01.123Z",
                            "user": {
                                "birthDate": "1980-03-01",
                                "firstName": "Maija",
                                "nickname": "Maju ",
                                "gender": "Female",
                                "lastName": "AINA-MEIKÄLÄINEN",
                                "sportId": 987654321,
                            },
                        }
                    ],
                    "pageable": {"page": 1, "size": 2, "total": 2},
                }
        if self.url.startswith("merit-group"):
            return {
                "content": [
                    {"id": 1, "name": "International judge, sport B", "isSportBound": True, "sportId": 2},
                    {
                        "id": 2,
                        "name": "Generic merit",
                    },
                ]
            }
        if self.url.startswith("merit"):
            return {
                "content": [
                    {
                        "id": 1,
                        "name": "A Judge",
                    },
                ]
            }
        if self.url.startswith("granted-merit"):
            return {
                "content": [
                    {
                        "id": 6,
                        "firstName": "Merja",
                        "nickname": "Merry",
                        "lastName": "Merit",
                        "grantedMerit": {
                            "grantingDate": today,
                            "validUntilDate": today,
                            "meritName": "A Judge",
                        },
                    }
                ],
            }
        if self.url.startswith("user-info"):
            return {
                "id": 6,
                "firstName": "Merja",
                "nickname": "Merry",
                "lastName": "Merit",
                "sportId": 567890123,
            }
        return {}


class TestSuomiSport(Suomisport):
    """Suomisport connector with a fake API session, without settings or a token."""

    def __init__(self) -> None:
        self.base_url = ""
        self.organization_id = "1"
        self.licence_types = ["Competition"]
        self.fetch_size = 1
        session = create_autospec(OAuth2Session, instance=True)
        session.get.side_effect = FakeResponse
        self.oauth = session


class SuomisportCase(TestCase):
    @override_settings(SUOMISPORT={"BASE_URL": "https://example.org/api/"})
    def test_missing_required_setting_raises(self) -> None:
        with self.assertRaises(KeyError):
            Suomisport()

    def test_get_licence_types(self) -> None:
        obj = TestSuomiSport()
        result = obj.get_licence_types()
        self.assertEqual(result[0]["id"], 5)

    def test_get_licences(self) -> None:
        obj = TestSuomiSport()
        result = obj.get_licences(1, 1)
        self.assertEqual(len(result), 2)

    @patch("results.connectors.suomisport.logger")
    def test_update_licences(self, mock_logger: MagicMock) -> None:
        User.objects.create_user("log")
        OrganizationFactory.create(sport_id=1)
        AthleteFactory.create(sport_id="123456789")
        obj = TestSuomiSport()
        obj.update_licences(update_only_latest=True, print_to_stdout=False)
        mock_logger.info.assert_called_with("Created new athlete from Suomisport: %s", "987654321")
        self.assertEqual(Athlete.objects.count(), 2)
        self.assertEqual(Athlete.objects.get(id=1).first_name, "Mattiab")
        self.assertEqual(Athlete.objects.get(id=2).gender, "W")
        self.assertEqual(Athlete.objects.get(id=2).first_name, "Maju")
        self.assertEqual(Athlete.objects.get(id=2).last_name, "Aina-Meikäläinen")

    def test_ignore_athlete_updates(self) -> None:
        User.objects.create_user("log")
        OrganizationFactory.create(sport_id=1)
        athlete = AthleteFactory.create(sport_id="123456789", no_auto_update=True)
        name = athlete.last_name
        obj = TestSuomiSport()
        obj.update_licences(update_only_latest=True, print_to_stdout=False)
        self.assertNotEqual(Athlete.objects.get(id=1).first_name, "Mattiab")
        self.assertEqual(Athlete.objects.get(id=1).last_name, name)

    @patch("results.connectors.suomisport.logger")
    def test_update_merits(self, mock_logger: MagicMock) -> None:
        User.objects.create_user("log")
        OrganizationFactory.create(sport_id=1)
        sport = SportFactory.create(suomisport_id=2)
        obj = TestSuomiSport()
        obj.update_judge_merits(print_to_stdout=False)
        mock_logger.info.assert_called_with("Created new athlete from Suomisport: %s", 567890123)
        self.assertEqual(Athlete.objects.count(), 1)
        self.assertEqual(Athlete.objects.get(id=1).first_name, "Merry")
        self.assertEqual(Athlete.objects.get(id=1).last_name, "Merit")
        self.assertEqual(Athlete.objects.get(id=1).gender, "U")
        info = require(Athlete.objects.get(id=1).info.first())
        self.assertEqual(info.value, "A Judge")
        self.assertEqual(info.sport, sport)
