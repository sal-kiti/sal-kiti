from django.contrib.auth.models import AnonymousUser, Group, User
from django.core import mail
from django.test import override_settings
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate

from results.models.events import Event, EventContact
from results.models.organizations import Area
from results.serializers.events import EventSerializer
from results.tests.factories.athletes import AthleteFactory
from results.tests.factories.categories import SportFactory
from results.tests.factories.competitions import CompetitionFactory
from results.tests.factories.events import EventContactFactory, EventFactory
from results.tests.factories.results import ResultFactory
from results.tests.utils import ResultsTestCase, require
from results.views.events import EventContactViewSet, EventViewSet


class EventTestCase(ResultsTestCase[Event]):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.user = User.objects.create(username="tester")
        self.group = Group.objects.create(name="testgroup")
        self.organization_user = User.objects.create(username="tester_2")
        self.organization_user.groups.add(self.group)
        self.staff_user = User.objects.create(username="staffuser", is_staff=True)
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.object = EventFactory.create()
        require(self.object.organization).group = self.group
        require(self.object.organization).save()
        self.data = {
            "name": self.object.name,
            "date_start": self.object.date_start.strftime("%Y-%m-%d"),
            "date_end": self.object.date_end.strftime("%Y-%m-%d"),
            "location": self.object.location,
            "organization": require(self.object.organization).pk,
        }
        self.newdata = {
            "name": "New Year",
            "date_start": self.object.date_start.strftime("%Y-%m-%d"),
            "date_end": self.object.date_end.strftime("%Y-%m-%d"),
            "location": "City Field",
            "organization": require(self.object.organization).pk,
            "toc_agreement": True,
        }
        self.updatedata = {"name": "Change Event"}
        self.url = "/api/events/"
        self.viewset = EventViewSet
        self.model = Event

    def _test_access_not_public(self, user: User | None, limit: str = "authenticated") -> Response:
        self.object.public = False
        self.object.save()
        request = self.factory.get(self.url + "1/")
        force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"get": "retrieve"})
        with self.settings(LIMIT_NON_PUBLIC_EVENT_AND_COMPETITION=limit):
            result = view(request, pk=self.object.pk)
        return result

    def test_event_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_access_object_without_user(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_event_access_object_with_normal_user(self) -> None:
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_event_access_object_without_organization_with_normal_user(self) -> None:
        self.object.organization = None
        self.object.save()
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("notes", response.data)

    def test_event_access_not_public_without_user_no_limit(self) -> None:
        response = self._test_access_not_public(user=None, limit="none")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_access_not_public_without_user(self) -> None:
        response = self._test_access_not_public(user=None, limit="authenticated")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_event_access_not_public_without_user_staff_limit(self) -> None:
        response = self._test_access_not_public(user=None, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_event_access_not_public_with_normal_user(self) -> None:
        response = self._test_access_not_public(user=self.user, limit="authenticated")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_access_not_public_with_normal_user_staff_limit(self) -> None:
        response = self._test_access_not_public(user=self.user, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_event_access_not_public_organization_user(self) -> None:
        response = self._test_access_not_public(user=self.organization_user, limit="authenticated")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_access_not_public_organization_user_staff_limit(self) -> None:
        response = self._test_access_not_public(user=self.organization_user, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_access_not_public_sports_manager_staff_limit(self) -> None:
        competition = CompetitionFactory.create(event=self.object)
        response = self._test_access_not_public(user=self.user, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.user.groups.add(require(require(competition.type.sport).manager))
        response = self._test_access_not_public(user=self.user, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_access_not_public_area_manager(self) -> None:
        area_group = Group.objects.create(name="AreaGroup")
        area = Area.objects.create(name="Area", abbreviation="A", manager=area_group)
        require(self.object.organization).areas.add(area)
        self.user.groups.add(area_group)
        response = self._test_access_not_public(user=self.user, limit="authenticated")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_access_not_public_area_manager_staff_limit(self) -> None:
        area_group = Group.objects.create(name="AreaGroup")
        area = Area.objects.create(name="Area", abbreviation="A", manager=area_group)
        require(self.object.organization).areas.add(area)
        self.user.groups.add(area_group)
        response = self._test_access_not_public(user=self.user, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_access_not_public_staff(self) -> None:
        response = self._test_access_not_public(user=self.staff_user, limit="authenticated")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_access_not_public_staff_staff_limit(self) -> None:
        response = self._test_access_not_public(user=self.staff_user, limit="staff")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_has_results(self) -> None:
        competition = CompetitionFactory.create(event=self.object, public=False)
        public_competition = CompetitionFactory.create(event=self.object, public=True)
        request = self.factory.get(self.url + "1/")
        view = self.viewset.as_view(actions={"get": "retrieve"})
        response = view(request, pk=self.object.pk)
        self.assertFalse(response.data["has_results"])
        ResultFactory.create(competition=competition, public=True)
        response = view(request, pk=self.object.pk)
        self.assertFalse(response.data["has_results"])
        result = ResultFactory.create(competition=public_competition, public=False)
        response = view(request, pk=self.object.pk)
        self.assertFalse(response.data["has_results"])
        result.public = True
        result.save()
        response = view(request, pk=self.object.pk)
        self.assertTrue(response.data["has_results"])

    def test_event_update_without_user(self) -> None:
        response = self._test_update(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_event_update_with_superuser(self) -> None:
        response = self._test_update(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_update_with_staffruser(self) -> None:
        response = self._test_update(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_update_with_organizational_user(self) -> None:
        self.object.locked = False
        self.object.save()
        response = self._test_update(user=self.organization_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_update_with_organizational_user_locked(self) -> None:
        response = self._test_update(user=self.organization_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_event_update_with_area_user_locked(self) -> None:
        area = Area.objects.create(name="Area 1", abbreviation="area1")
        self.user.groups.add(require(area.manager))
        require(self.object.organization).areas.add(area)
        response = self._test_update(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_update_with_sport_manager_no_sport_competition(self) -> None:
        sport = SportFactory.create()
        other_sport = SportFactory.create(abbreviation="other")
        CompetitionFactory.create(event=self.object, type__sport=other_sport)
        self.user.groups.add(require(sport.manager))
        response = self._test_update(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_event_update_with_sport_manager(self) -> None:
        competition = CompetitionFactory.create(event=self.object)
        self.user.groups.add(require(require(competition.type.sport).manager))
        response = self._test_update(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_update_without_organization_with_sport_manager(self) -> None:
        competition = CompetitionFactory.create(event=self.object)
        self.object.organization = None
        self.object.save()
        self.user.groups.add(require(require(competition.type.sport).manager))
        response = self._test_patch(user=self.user, data=self.updatedata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_event_update_with_competition_without_sport_with_normal_user(self) -> None:
        competition = CompetitionFactory.create(event=self.object)
        competition.type.sport = None
        competition.type.save()
        response = self._test_update(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_event_update_with_normal_user(self) -> None:
        response = self._test_update(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_event_publish_with_staffruser(self) -> None:
        self.object.public = False
        self.object.save()
        response = self._test_patch(user=self.staff_user, data={"public": True})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    @override_settings(EVENT_PUBLISH_REQUIRES_STAFF=False)
    def test_event_publish_with_organizational_user_permitted(self) -> None:
        self.object.locked = False
        self.object.public = False
        self.object.save()
        response = self._test_patch(user=self.organization_user, data={"public": True})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    @override_settings(EVENT_PUBLISH_REQUIRES_STAFF=True)
    def test_event_publish_with_organizational_user_not_permitted(self) -> None:
        self.object.locked = False
        self.object.public = False
        self.object.save()
        response = self._test_patch(user=self.organization_user, data={"public": True})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_event_create_without_user(self) -> None:
        response = self._test_create(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_event_create_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_event_create_existing_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_event_create_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_event_create_existing_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_event_create_with_organization_user(self) -> None:
        response = self._test_create(user=self.organization_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            mail.outbox[0].subject, "New event created by " + require(self.object.organization).abbreviation
        )

    def test_event_create_locked_with_organization_user(self) -> None:
        response = self._test_create(user=self.organization_user, data={**self.newdata, "locked": True})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data["detail"], "No permission to alter or create a locked event.")

    def test_event_serializer_with_anonymous_user(self) -> None:
        request = APIRequestFactory().post(self.url)
        request.user = AnonymousUser()
        serializer = EventSerializer(data=self.newdata, context={"request": request})
        with self.assertRaises(NotAuthenticated):
            serializer.is_valid()

    def test_event_create_with_normal_user(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_event_delete_with_user(self) -> None:
        response = self._test_delete(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_event_delete_with_organization_user(self) -> None:
        self.object.locked = False
        self.object.save()
        response = self._test_delete(user=self.organization_user)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_event_delete_approved_with_organization_user(self) -> None:
        self.object.locked = True
        self.object.save()
        response = self._test_delete(user=self.organization_user)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    @override_settings(APPROVE_COMPETITIONS_WITH_EVENT=False)
    def test_event_approval_do_not_approve_competitions(self) -> None:
        competition = CompetitionFactory.create(event=self.object)
        self._test_patch(user=self.staff_user, data={"approved": True})
        competition.refresh_from_db()
        self.assertFalse(competition.approved)

    @override_settings(APPROVE_COMPETITIONS_WITH_EVENT=True)
    def test_event_approval_approve_competitions(self) -> None:
        competition = CompetitionFactory.create(event=self.object)
        self._test_patch(user=self.staff_user, data={"approved": True})
        competition.refresh_from_db()
        self.assertTrue(competition.approved)

    @override_settings(REMOVE_COMPETITION_APPROVAL_WITH_EVENT=False)
    def test_event_remove_approval_do_not_remove_competition_approval(self) -> None:
        self.object.approved = True
        self.object.save()
        competition = CompetitionFactory.create(event=self.object, approved=True)
        self._test_patch(user=self.staff_user, data={"approved": False})
        competition.refresh_from_db()
        self.assertTrue(competition.approved)

    @override_settings(REMOVE_COMPETITION_APPROVAL_WITH_EVENT=True)
    def test_event_remove_approval_remove_competition_approval(self) -> None:
        self.object.approved = True
        self.object.save()
        competition = CompetitionFactory.create(event=self.object, approved=True)
        self._test_patch(user=self.staff_user, data={"approved": False})
        competition.refresh_from_db()
        self.assertFalse(competition.approved)

    def test_event_include_competitions(self) -> None:
        competition = CompetitionFactory.create(event=self.object)
        self._test_patch(user=self.staff_user, data={"approved": True, "include_competitions": True})
        competition.refresh_from_db()
        self.assertTrue(competition.approved)

    def test_event_include_competitions_remove(self) -> None:
        self.object.approved = True
        self.object.save()
        competition = CompetitionFactory.create(event=self.object, approved=True)
        self._test_patch(user=self.staff_user, data={"approved": False, "include_competitions": True})
        competition.refresh_from_db()
        self.assertFalse(competition.approved)

    def test_event_patch_with_json_array_body(self) -> None:
        request = self.factory.patch(self.url + "1/", [{"approved": True}], format="json")
        force_authenticate(request, user=self.staff_user)
        response = self.viewset.as_view(actions={"patch": "partial_update"})(request, pk=1)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_event_perform_update_without_instance(self) -> None:
        serializer = EventSerializer(data={})
        with self.assertRaises(RuntimeError):
            EventViewSet().perform_update(serializer)

    def test_event_delete_with_superuser(self) -> None:
        response = self._test_delete(user=self.superuser)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_event_delete_with_staffuser(self) -> None:
        response = self._test_delete(user=self.staff_user)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class EventContactTestCase(ResultsTestCase[EventContact]):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.user = User.objects.create(username="tester")
        self.group = Group.objects.create(name="testgroup")
        self.organization_user = User.objects.create(username="tester_2")
        self.organization_user.groups.add(self.group)
        self.staff_user = User.objects.create(username="staffuser", is_staff=True)
        self.athlete = AthleteFactory.create()
        self.object = EventContactFactory.create(athlete=self.athlete)
        require(self.object.event.organization).group = self.group
        require(self.object.event.organization).save()
        self.data = {
            "event": self.object.event.pk,
            "first_name": self.object.first_name,
            "last_name": self.object.last_name,
            "type": self.object.type,
            "email": self.object.email,
            "phone": self.object.phone,
        }
        self.newdata = {
            "event": self.object.event.pk,
            "first_name": self.athlete.first_name,
            "last_name": self.athlete.last_name,
            "type": "manager",
            "email": "manager@example.org",
            "phone": "+1234567890",
            "athlete": self.athlete.id,
        }
        self.url = "/api/eventcontacts/"
        self.viewset = EventContactViewSet
        self.model = EventContact

    def test_eventcontact_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_eventcontact_access_object_without_user(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_eventcontact_access_object_with_normal_user(self) -> None:
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_eventcontact_access_object_with_organization_user(self) -> None:
        response = self._test_access(user=self.organization_user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_eventcontact_create_existing_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_eventcontact_create_with_organization_user(self) -> None:
        response = self._test_create(user=self.organization_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.object.event.locked = False
        self.object.event.save()
        response = self._test_create(user=self.organization_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_eventcontact_area_manager_can_manage_locked_event(self) -> None:
        area = Area.objects.create(name="Area 1", abbreviation="area1")
        self.user.groups.add(require(area.manager))
        require(self.object.event.organization).areas.add(area)
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response = self._test_create(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        response = self._test_delete(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_eventcontact_cannot_be_moved_to_unmanaged_event(self) -> None:
        self.object.event.locked = False
        self.object.event.save()
        other_event = EventFactory.create()
        response = self._test_patch(user=self.organization_user, data={"event": other_event.pk})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.object.refresh_from_db()
        self.assertNotEqual(self.object.event_id, other_event.pk)

    def test_eventcontact_delete_with_organization_user(self) -> None:
        self.object.event.locked = False
        self.object.event.save()
        response = self._test_delete(user=self.organization_user)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_eventcontact_delete_with_organization_user_locked_event(self) -> None:
        response = self._test_delete(user=self.organization_user)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
