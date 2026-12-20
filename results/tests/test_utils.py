from django.contrib.auth.models import User
from django.core import mail
from django.db.models import QuerySet
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework import status

from results.mixins.eager_loading import eager_load
from results.models.sports import Sport
from results.serializers.athletes import AthleteSerializer
from results.serializers.sports import SportSerializer
from results.tests.factories.competitions import CompetitionFactory
from results.tests.factories.events import EventFactory
from results.utils.custom_validation import CustomValidation
from results.utils.notification import competition_creation_notification, event_creation_notification
from results.utils.pagination import CustomPagePagination


class CustomValidationTestCase(SimpleTestCase):
    def test_field_error_with_status_code(self) -> None:
        error = CustomValidation("No permission.", "publish", status.HTTP_403_FORBIDDEN)
        self.assertEqual(error.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(error.detail, {"publish": "No permission."})

    def test_default_detail_without_field_or_status_code(self) -> None:
        error = CustomValidation("Ignored.", None, None)
        self.assertEqual(error.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(error.detail, {"detail": "A server error occurred."})


class CustomPagePaginationTestCase(SimpleTestCase):
    def test_paginated_response_requires_a_page(self) -> None:
        with self.assertRaises(RuntimeError):
            CustomPagePagination().get_paginated_response([])


@override_settings(
    EVENT_CREATION_NOTIFICATION_ADDRESSES=["event@example.org"],
    COMPETITION_CREATION_NOTIFICATION_ADDRESSES=["competition@example.org"],
    COMPETITION_CREATION_NOTIFICATION_IF_EVENT_UNAPPROVED=True,
)
class NotificationWithoutOrganizationTestCase(TestCase):
    """An organization can be deleted later (SET_NULL); notifications must still work."""

    def setUp(self) -> None:
        # Without a request user, the change log records changes for DEFAULT_LOG_USER_ID, which must exist.
        User.objects.create(username="tester")

    def test_event_notification(self) -> None:
        event = EventFactory.create()
        event.organization = None
        mail.outbox = []
        event_creation_notification(event)
        self.assertEqual(mail.outbox[0].subject, "New event created by ")

    def test_competition_notification(self) -> None:
        competition = CompetitionFactory.create()
        competition.organization = None
        mail.outbox = []
        competition_creation_notification(competition)
        self.assertEqual(mail.outbox[0].subject, "New competition created by ")


class EagerLoadTestCase(TestCase):
    def test_serializer_with_mixin(self) -> None:
        queryset = eager_load(AthleteSerializer, Sport.objects.all())
        self.assertIsInstance(queryset, QuerySet)

    def test_serializer_without_mixin(self) -> None:
        with self.assertRaises(TypeError):
            eager_load(SportSerializer, Sport.objects.all())
