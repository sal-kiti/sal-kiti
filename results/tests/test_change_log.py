from django.conf import settings
from django.contrib.admin.models import ADDITION, DELETION, LogEntry
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from results.middleware.current_user import get_current_user
from results.models.sports import Sport


class ChangeLogUserTestCase(APITestCase):
    """The change log records the user who made the request, through the whole middleware stack."""

    def setUp(self) -> None:
        self.default_log_user = User.objects.create(id=settings.DEFAULT_LOG_USER_ID, username="default")
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.other_user = User.objects.create(username="other", is_superuser=True)

    def _create_sport(self, user: User, abbreviation: str) -> Sport:
        self.client.force_authenticate(user=user)
        response = self.client.post("/api/sports/", {"name": abbreviation, "abbreviation": abbreviation})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return Sport.objects.get(pk=response.data["id"])

    def _addition_log_user(self, sport: Sport) -> User:
        return LogEntry.objects.get(object_id=sport.pk, action_flag=ADDITION, content_type__model="sport").user

    def test_logs_the_request_user(self) -> None:
        sport = self._create_sport(self.superuser, "S1")
        self.assertEqual(self._addition_log_user(sport), self.superuser)

    def test_logs_each_request_with_its_own_user(self) -> None:
        first = self._create_sport(self.superuser, "S1")
        second = self._create_sport(self.other_user, "S2")
        self.assertEqual(self._addition_log_user(first), self.superuser)
        self.assertEqual(self._addition_log_user(second), self.other_user)

    def test_user_is_cleared_after_the_request(self) -> None:
        self._create_sport(self.superuser, "S1")
        self.assertIsNone(get_current_user())

    def test_changes_outside_a_request_are_logged_for_the_default_user(self) -> None:
        sport = Sport.objects.create(name="Shell", abbreviation="SH")
        self.assertEqual(self._addition_log_user(sport), self.default_log_user)


class ChangeLogEntryTestCase(APITestCase):
    def setUp(self) -> None:
        User.objects.create(id=settings.DEFAULT_LOG_USER_ID, username="default")

    def test_addition_and_deletion_entries(self) -> None:
        sport = Sport.objects.create(name="N" * 250, abbreviation="A")
        sport_id = sport.pk
        sport.delete()
        entries = LogEntry.objects.filter(object_id=str(sport_id), content_type__model="sport")
        addition = entries.get(action_flag=ADDITION)
        self.assertEqual(addition.change_message, '[{"added": {}}, {"changed": {"fields": []}}]')
        self.assertEqual(len(addition.object_repr), 200)
        self.assertEqual(entries.get(action_flag=DELETION).change_message, "Deleted")

    def test_delete_returns_the_deleted_counts(self) -> None:
        sport = Sport.objects.create(name="Sport", abbreviation="S")
        self.assertEqual(sport.delete(), (1, {"results.Sport": 1}))
