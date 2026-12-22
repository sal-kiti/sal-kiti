from datetime import timedelta

from django.contrib.auth.models import AnonymousUser, Group, User
from django.core import mail
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate

from results.models.competitions import (
    Competition,
    CompetitionLayout,
    CompetitionLevel,
    CompetitionResultType,
    CompetitionType,
)
from results.models.organizations import Area
from results.serializers.competitions import CompetitionSerializer
from results.tests.factories.competitions import (
    CompetitionFactory,
    CompetitionLayoutFactory,
    CompetitionLevelFactory,
    CompetitionResultTypeFactory,
    CompetitionTypeFactory,
)
from results.tests.factories.events import EventFactory
from results.tests.factories.results import ResultFactory
from results.tests.utils import RequestData, ResultsTestCase, require
from results.views.competitions import (
    CompetitionLayoutViewSet,
    CompetitionLevelViewSet,
    CompetitionResultTypeViewSet,
    CompetitionTypeViewSet,
    CompetitionViewSet,
)


class CompetitionLevelTestCase(ResultsTestCase[CompetitionLevel]):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.user = User.objects.create(username="tester")
        self.staff_user = User.objects.create(username="staffuser", is_staff=True)
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.object = CompetitionLevelFactory.create()
        self.data = {
            "name": self.object.name,
            "abbreviation": self.object.abbreviation,
            "historical": self.object.historical,
        }
        self.newdata = {"name": "Championships", "abbreviation": "Champ"}
        self.url = "/api/competitionlevels/"
        self.viewset = CompetitionLevelViewSet
        self.model = CompetitionLevel

    def test_competition_level_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_level_access_object_without_user(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_competition_level_access_object_with_normal_user(self) -> None:
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_competition_level_update_without_user(self) -> None:
        response = self._test_update(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_competition_level_update_with_superuser(self) -> None:
        response = self._test_update(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_level_update_with_staffruser(self) -> None:
        response = self._test_update(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_level_update_with_normal_user(self) -> None:
        response = self._test_update(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_level_create_without_user(self) -> None:
        response = self._test_create(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_competition_level_create_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_competition_level_create_existing_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_competition_level_create_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_competition_level_create_existing_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_competition_level_create_with_normal_user(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_level_delete_with_user(self) -> None:
        response = self._test_delete(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_level_delete_with_superuser(self) -> None:
        response = self._test_delete(user=self.superuser)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_competition_level_delete_with_staffuser(self) -> None:
        response = self._test_delete(user=self.staff_user)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class CompetitionTypeTestCase(ResultsTestCase[CompetitionType]):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.user = User.objects.create(username="tester")
        self.staff_user = User.objects.create(username="staffuser", is_staff=True)
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.object = CompetitionTypeFactory.create()
        self.data = {
            "name": self.object.name,
            "abbreviation": self.object.abbreviation,
            "number_of_rounds": self.object.number_of_rounds,
            "max_result": self.object.max_result,
            "min_result": self.object.min_result,
            "historical": self.object.historical,
        }
        self.newdata = {"name": "50 yards", "abbreviation": "50y", "number_of_rounds": 2}
        self.url = "/api/competitiontypes/"
        self.viewset = CompetitionTypeViewSet
        self.model = CompetitionType

    def test_competition_type_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_type_access_object_without_user(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            if key in ["max_result", "min_result"]:
                self.assertEqual(response.data[key], str(self.data[key]))
            else:
                self.assertEqual(response.data[key], self.data[key])

    def test_competition_type_access_object_with_normal_user(self) -> None:
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            if key in ["max_result", "min_result"]:
                self.assertEqual(response.data[key], str(self.data[key]))
            else:
                self.assertEqual(response.data[key], self.data[key])

    def test_competition_type_update_without_user(self) -> None:
        response = self._test_update(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_competition_type_update_with_superuser(self) -> None:
        response = self._test_update(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_type_update_with_staffruser(self) -> None:
        response = self._test_update(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_type_update_with_normal_user(self) -> None:
        response = self._test_update(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_type_create_without_user(self) -> None:
        response = self._test_create(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_competition_type_create_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_competition_type_create_existing_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_competition_type_create_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_competition_type_create_existing_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_competition_type_create_with_normal_user(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_type_delete_with_user(self) -> None:
        response = self._test_delete(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_type_delete_with_superuser(self) -> None:
        response = self._test_delete(user=self.superuser)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_competition_type_delete_with_staffuser(self) -> None:
        response = self._test_delete(user=self.staff_user)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class CompetitionResultTypeTestCase(ResultsTestCase[CompetitionResultType]):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.user = User.objects.create(username="tester")
        self.staff_user = User.objects.create(username="staffuser", is_staff=True)
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.object = CompetitionResultTypeFactory.create()
        self.data = {
            "competition_type": self.object.competition_type.id,
            "name": self.object.name,
            "abbreviation": self.object.abbreviation,
            "max_result": self.object.max_result,
            "min_result": self.object.min_result,
        }
        self.newdata = {"competition_type": self.object.competition_type.id, "name": "Finals", "abbreviation": "fin"}
        self.url = "/api/competitionresulttypes/"
        self.viewset = CompetitionResultTypeViewSet
        self.model = CompetitionResultType

    def test_competition_result_type_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_result_type_access_object_without_user(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            if key in ["max_result", "min_result"]:
                self.assertEqual(response.data[key], str(self.data[key]))
            else:
                self.assertEqual(response.data[key], self.data[key])

    def test_competition_result_type_access_object_with_normal_user(self) -> None:
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            if key in ["max_result", "min_result"]:
                self.assertEqual(response.data[key], str(self.data[key]))
            else:
                self.assertEqual(response.data[key], self.data[key])

    def test_competition_result_type_update_without_user(self) -> None:
        response = self._test_update(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_competition_result_type_update_with_superuser(self) -> None:
        response = self._test_update(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_result_type_update_with_staffruser(self) -> None:
        response = self._test_update(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_result_type_update_with_normal_user(self) -> None:
        response = self._test_update(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_result_type_create_without_user(self) -> None:
        response = self._test_create(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_competition_result_type_create_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_competition_result_type_create_existing_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_competition_result_type_create_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_competition_result_type_create_existing_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_competition_result_type_create_with_normal_user(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_result_type_delete_with_user(self) -> None:
        response = self._test_delete(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_result_type_delete_with_superuser(self) -> None:
        response = self._test_delete(user=self.superuser)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_competition_result_type_delete_with_staffuser(self) -> None:
        response = self._test_delete(user=self.staff_user)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class CompetitionLayoutTestCase(TestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.user = User.objects.create(username="tester")
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.object = CompetitionLayoutFactory.create()
        self.data = {
            "type": self.object.type,
            "name": self.object.name,
            "label": self.object.label,
            "block": self.object.block,
            "row": self.object.row,
            "col": self.object.col,
            "order": self.object.order,
            "hide": self.object.hide,
            "show": self.object.show,
        }
        self.newdata = {
            "type": self.object.type,
            "name": self.object.name,
            "label": self.object.label,
            "block": 2,
            "row": 2,
            "col": 2,
            "order": 2,
            "hide": self.object.hide,
            "show": self.object.show,
        }
        self.url = "/api/competitiontypelayouts/"
        self.viewset = CompetitionLayoutViewSet
        self.model = CompetitionLayout

    def test_competition_type_layout_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_type_layout_access_object_without_user(self) -> None:
        request = self.factory.get(self.url + "1/")
        view = self.viewset.as_view(actions={"get": "retrieve"})
        response = view(request, pk=self.object.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_competition_type_layout_update_without_user(self) -> None:
        request = self.factory.post(self.url + "1/", self.newdata)
        view = self.viewset.as_view(actions={"put": "update"})
        response = view(request, pk=1)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_competition_type_layout_create_without_user(self) -> None:
        request = self.factory.post(self.url, self.newdata)
        view = self.viewset.as_view(actions={"post": "create"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_competition_type_layout_access_object_with_normal_user(self) -> None:
        request = self.factory.get(self.url + "1/")
        force_authenticate(request, user=self.user)
        view = self.viewset.as_view(actions={"get": "retrieve"})
        response = view(request, pk=self.object.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_competition_type_layout_update_with_normal_user(self) -> None:
        request = self.factory.post(self.url + "1/", self.newdata)
        force_authenticate(request, user=self.user)
        view = self.viewset.as_view(actions={"put": "update"})
        response = view(request, pk=1)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_type_layout_create_with_normal_user(self) -> None:
        request = self.factory.post(self.url, self.newdata)
        force_authenticate(request, user=self.user)
        view = self.viewset.as_view(actions={"post": "create"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_type_layout_update_with_superuser(self) -> None:
        request = self.factory.put(self.url + "1/", self.newdata)
        force_authenticate(request, user=self.superuser)
        view = self.viewset.as_view(actions={"put": "update"})
        response = view(request, pk=1)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_type_layout_create_with_superuser(self) -> None:
        request = self.factory.post(self.url, self.newdata)
        force_authenticate(request, user=self.superuser)
        view = self.viewset.as_view(actions={"post": "create"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)

    def test_competition_type_layout_create_existing_with_superuser(self) -> None:
        request = self.factory.post(self.url, self.data)
        force_authenticate(request, user=self.superuser)
        view = self.viewset.as_view(actions={"post": "create"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(self.model.objects.all().count(), 1)

    def test_competition_type_layout_delete_with_user(self) -> None:
        request = self.factory.delete(self.url + "1/")
        force_authenticate(request, user=self.user)
        view = self.viewset.as_view(actions={"delete": "destroy"})
        response = view(request, pk=1)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_type_layout_delete_with_superuser(self) -> None:
        request = self.factory.delete(self.url + "1/")
        force_authenticate(request, user=self.superuser)
        view = self.viewset.as_view(actions={"delete": "destroy"})
        response = view(request, pk=1)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class CompetitionNotificationTestCase(TestCase):
    def setUp(self) -> None:
        self.superuser = User.objects.create(username="superuser", is_superuser=True)

    def test_competition_create_no_notification(self) -> None:
        competition = CompetitionFactory.create()
        self.assertEqual(
            "New event created by " + require(require(competition.event).organization).abbreviation,
            mail.outbox[len(mail.outbox) - 1].subject,
        )

    def test_competition_create_notification_event_approved(self) -> None:
        event = EventFactory.create(approved=True)
        competition = CompetitionFactory.create(event=event)
        self.assertEqual(
            "New competition created by " + require(competition.organization).abbreviation,
            mail.outbox[len(mail.outbox) - 1].subject,
        )

    @override_settings(COMPETITION_CREATION_NOTIFICATION_IF_EVENT_UNAPPROVED=True)
    def test_competition_create_notification(self) -> None:
        competition = CompetitionFactory.create()
        self.assertEqual(
            "New competition created by " + require(competition.organization).abbreviation,
            mail.outbox[len(mail.outbox) - 1].subject,
        )

    @override_settings(
        COMPETITION_CREATION_NOTIFICATION_IF_EVENT_UNAPPROVED=True, COMPETITION_CREATION_NOTIFY_SPORT_MANAGERS=True
    )
    def test_competition_notify_sport_managers(self) -> None:
        event = EventFactory.create(approved=True)
        competition_type = CompetitionTypeFactory.create()
        group = Group.objects.create(name="Test Managers")
        require(competition_type.sport).manager = group
        require(competition_type.sport).save()
        # Reload, so the notification reads the manager from the database like in production.
        competition_type = CompetitionType.objects.get(pk=competition_type.pk)
        manager = User.objects.create(username="manager", email="manager@example.org")
        manager.groups.add(group)
        another_manager = User.objects.create(username="another_manager", email="")
        another_manager.groups.add(group)
        mail.outbox = []
        CompetitionFactory.create(event=event, type=competition_type)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(len(mail.outbox[0].to), 3)
        self.assertIn("manager@example.org", mail.outbox[0].to)

    @override_settings(
        COMPETITION_CREATION_NOTIFICATION_IF_EVENT_UNAPPROVED=False, COMPETITION_CREATION_NOTIFY_SPORT_MANAGERS=True
    )
    def test_competition_notify_sport_managers_first_time_even_if_event_unapproved(self) -> None:
        event = EventFactory.create(approved=False)
        managed_competition_type = CompetitionTypeFactory.create(abbreviation="First")
        another_competition_type = CompetitionTypeFactory.create(abbreviation="Second")
        group = Group.objects.create(name="Test Managers")
        require(managed_competition_type.sport).manager = group
        require(managed_competition_type.sport).save()
        managed_competition_type = CompetitionType.objects.get(pk=managed_competition_type.pk)
        manager = User.objects.create(username="manager", email="manager@example.org")
        manager.groups.add(group)
        another_manager = User.objects.create(username="another_manager", email="")
        another_manager.groups.add(group)
        mail.outbox = []
        CompetitionFactory.create(name="Another", event=event, type=another_competition_type)
        self.assertEqual(len(mail.outbox), 0)
        CompetitionFactory.create(name="notify", event=event, type=managed_competition_type)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("manager@example.org", mail.outbox[0].to)
        mail.outbox = []
        CompetitionFactory.create(name="no_notify", event=event, type=managed_competition_type)
        self.assertEqual(len(mail.outbox), 0)


class CompetitionTestCase(ResultsTestCase[Competition]):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.user = User.objects.create(username="tester")
        self.group = Group.objects.create(name="testgroup")
        self.organization_user = User.objects.create(username="tester_2")
        self.organization_user.groups.add(self.group)
        self.staff_user = User.objects.create(username="staffuser", is_staff=True)
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.object = CompetitionFactory.create()
        require(self.object.organization).group = self.group
        require(self.object.organization).save()
        event_organization = require(require(self.object.event).organization)
        event_organization.group = self.group
        event_organization.group.save()
        self.data = {
            "name": self.object.name,
            "date_start": self.object.date_start.strftime("%Y-%m-%d"),
            "date_end": self.object.date_end.strftime("%Y-%m-%d"),
            "location": self.object.location,
            "type": self.object.type.pk,
            "level": self.object.level.pk,
            "organization": require(self.object.organization).pk,
            "event": require(self.object.event).pk,
            "locked": self.object.locked,
            "public": self.object.public,
        }
        self.newdata = {
            "name": "Village Yearly",
            "date_start": self.object.date_start.strftime("%Y-%m-%d"),
            "date_end": self.object.date_end.strftime("%Y-%m-%d"),
            "location": "Village Field",
            "type": self.object.type.pk,
            "level": self.object.level.pk,
            "organization": require(self.object.organization).pk,
            "event": require(self.object.event).pk,
        }
        self.updatedata = {"name": "Change Competition"}
        self.url = "/api/competitions/"
        self.viewset = CompetitionViewSet
        self.model = Competition

    def _test_access_not_public(self, user: User | None, limit: str = "authenticated") -> Response:
        self.object.public = False
        self.object.save()
        request = self.factory.get(self.url + "1/")
        force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"get": "retrieve"})
        with self.settings(LIMIT_NON_PUBLIC_EVENT_AND_COMPETITION=limit):
            result = view(request, pk=self.object.pk)
        return result

    def _test_create(self, user: User | None, data: RequestData, locked: bool = True) -> Response:
        if not locked:
            require(self.object.event).locked = False
            require(self.object.event).save()
        request = self.factory.post(self.url, data)
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"post": "create"})
        return view(request)

    def _test_delete(self, user: User | None, locked: bool = True) -> Response:
        if not locked:
            require(self.object.event).locked = False
            require(self.object.event).save()
        request = self.factory.delete(self.url + "1/")
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"delete": "destroy"})
        return view(request, pk=1)

    def _test_update(self, user: User | None, data: RequestData, locked: bool = True) -> Response:
        if not locked:
            require(self.object.event).locked = False
            require(self.object.event).save()
        request = self.factory.put(self.url + "1/", data)
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"put": "update"})
        return view(request, pk=1)

    def _test_patch(self, user: User | None, data: RequestData, locked: bool = True) -> Response:
        if not locked:
            require(self.object.event).locked = False
            require(self.object.event).save()
        request = self.factory.patch(self.url + "1/", data)
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"patch": "partial_update"})
        return view(request, pk=1)

    def test_competition_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_access_object_without_user(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_competition_access_object_with_normal_user(self) -> None:
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_competition_access_not_public_without_user_no_limit(self) -> None:
        response = self._test_access_not_public(user=None, limit="none")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_access_not_public_without_user(self) -> None:
        response = self._test_access_not_public(user=None, limit="authenticated")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_competition_access_not_public_without_user_staff_limit(self) -> None:
        response = self._test_access_not_public(user=None, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_competition_access_not_public_with_normal_user(self) -> None:
        response = self._test_access_not_public(user=self.user, limit="authenticated")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_access_not_public_with_normal_user_staff_limit(self) -> None:
        response = self._test_access_not_public(user=self.user, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_competition_access_not_public_organization_user(self) -> None:
        response = self._test_access_not_public(user=self.organization_user, limit="authenticated")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_access_not_public_organization_user_staff_limit(self) -> None:
        response = self._test_access_not_public(user=self.organization_user, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_access_not_public_sports_manager(self) -> None:
        self.user.groups.add(require(require(self.object.type.sport).manager))
        response = self._test_access_not_public(user=self.user, limit="authenticated")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_access_not_public_sports_manager_staff_limit(self) -> None:
        self.user.groups.add(require(require(self.object.type.sport).manager))
        response = self._test_access_not_public(user=self.user, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_access_not_public_area_manager(self) -> None:
        area_group = Group.objects.create(name="AreaGroup")
        area = Area.objects.create(name="Area", abbreviation="A", manager=area_group)
        require(self.object.organization).areas.add(area)
        self.user.groups.add(area_group)
        response = self._test_access_not_public(user=self.user, limit="authenticated")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_access_not_public_area_manager_staff_limit(self) -> None:
        area_group = Group.objects.create(name="AreaGroup")
        area = Area.objects.create(name="Area", abbreviation="A", manager=area_group)
        require(self.object.organization).areas.add(area)
        self.user.groups.add(area_group)
        response = self._test_access_not_public(user=self.user, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_access_not_public_staff(self) -> None:
        response = self._test_access_not_public(user=self.staff_user, limit="authenticated")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_access_not_public_staff_staff_limit(self) -> None:
        response = self._test_access_not_public(user=self.staff_user, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_has_results(self) -> None:
        request = self.factory.get(self.url + "1/")
        view = self.viewset.as_view(actions={"get": "retrieve"})
        response = view(request, pk=self.object.pk)
        self.assertFalse(response.data["has_results"])
        result = ResultFactory.create(competition=self.object, public=False)
        response = view(request, pk=self.object.pk)
        self.assertFalse(response.data["has_results"])
        result.public = True
        result.save()
        response = view(request, pk=self.object.pk)
        self.assertTrue(response.data["has_results"])

    def test_competition_update_without_user(self) -> None:
        response = self._test_update(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_competition_update_with_superuser(self) -> None:
        response = self._test_update(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_update_with_staffruser(self) -> None:
        response = self._test_update(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_update_with_organizational_user(self) -> None:
        self.object.locked = False
        self.object.save()
        response = self._test_update(user=self.organization_user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_update_with_organizational_user_locked(self) -> None:
        response = self._test_update(user=self.organization_user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_area_competition_update_with_area_user(self) -> None:
        self.object.level.area_competition = True
        self.object.level.save()
        area = Area.objects.create(name="Area 1", abbreviation="area1")
        self.user.groups.add(require(area.manager))
        require(self.object.organization).areas.add(area)
        response = self._test_update(user=self.user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_update_with_sport_manager(self) -> None:
        self.user.groups.add(require(require(self.object.type.sport).manager))
        response = self._test_update(user=self.user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_locked_competition_update_with_sport_manager(self) -> None:
        self.user.groups.add(require(require(self.object.type.sport).manager))
        response = self._test_update(user=self.user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_update_with_organizational_user_event_locked(self) -> None:
        self.object.locked = False
        self.object.save()
        response = self._test_update(user=self.organization_user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_update_without_sport_with_normal_user(self) -> None:
        self.object.type.sport = None
        self.object.type.save()
        response = self._test_update(user=self.user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_delete_in_event_without_organization_with_organizational_user(self) -> None:
        self.object.locked = False
        self.object.save()
        event = require(self.object.event)
        event.organization = None
        event.save()
        response = self._test_delete(user=self.organization_user, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_patch_without_event_with_organizational_user(self) -> None:
        self.object.locked = False
        self.object.event = None
        self.object.save()
        response = self._test_patch(user=self.organization_user, data=self.updatedata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_competition_patch_future_time_with_staffuser(self) -> None:
        response = self._test_patch(
            user=self.staff_user,
            data={"date_end": (require(self.object.event).date_end + timedelta(days=1)).strftime("%Y-%m-%d")},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_competition_patch_past_time_with_staffuser(self) -> None:
        response = self._test_patch(
            user=self.staff_user,
            data={"date_start": (require(self.object.event).date_start + timedelta(days=-1)).strftime("%Y-%m-%d")},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_competition_update_with_normal_user(self) -> None:
        response = self._test_update(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_publish_with_staffruser(self) -> None:
        self.object.public = False
        self.object.save()
        response = self._test_patch(user=self.staff_user, data={"public": True})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    @override_settings(COMPETITION_PUBLISH_REQUIRES_STAFF=False)
    def test_competition_publish_with_organizational_user_permitted(self) -> None:
        self.object.locked = False
        self.object.public = False
        self.object.save()
        response = self._test_patch(user=self.organization_user, data={"public": True}, locked=False)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    @override_settings(COMPETITION_PUBLISH_REQUIRES_STAFF=True)
    def test_competition_publish_with_organizational_user_not_permitted(self) -> None:
        self.object.locked = False
        self.object.public = False
        self.object.save()
        response = self._test_patch(user=self.organization_user, data={"public": True}, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_create_without_user(self) -> None:
        response = self._test_create(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_competition_create_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_competition_create_existing_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_competition_create_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_competition_create_existing_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_competition_create_with_organization_user(self) -> None:
        response = self._test_create(user=self.organization_user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_create_with_organization_user_not_locked_competition(self) -> None:
        response = self._test_create(user=self.organization_user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_competition_serializer_with_anonymous_user(self) -> None:
        request = APIRequestFactory().post(self.url)
        request.user = AnonymousUser()
        serializer = CompetitionSerializer(data=self.newdata, context={"request": request})
        with self.assertRaises(NotAuthenticated):
            serializer.is_valid()

    def test_competition_create_with_normal_user(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_delete_with_user(self) -> None:
        response = self._test_delete(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_competition_delete_with_superuser(self) -> None:
        response = self._test_delete(user=self.superuser)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_competition_delete_with_staffuser(self) -> None:
        response = self._test_delete(user=self.staff_user)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
