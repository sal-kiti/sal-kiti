from datetime import date, timedelta

from django.contrib.auth.models import AnonymousUser, User
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.exceptions import NotAuthenticated, PermissionDenied
from rest_framework.test import APIRequestFactory

from results.models.athletes import Athlete, AthleteInformation
from results.serializers.athletes import AthleteSerializer
from results.tests.factories.athletes import AthleteFactory, AthleteInformationFactory
from results.tests.factories.categories import SportFactory
from results.tests.utils import ResultsTestCase, require
from results.views.athletes import AthleteInformationViewSet, AthleteViewSet


class AthleteTestCase(ResultsTestCase[Athlete]):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.user = User.objects.create(username="tester")
        self.staff_user = User.objects.create(username="staffuser", is_staff=True)
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.object = AthleteFactory.create()
        self.data = {
            "id": 1,
            "first_name": self.object.first_name,
            "last_name": self.object.last_name,
            "sport_id": self.object.sport_id,
            "organization": require(self.object.organization).pk,
            "date_of_birth": require(self.object.date_of_birth).strftime("%Y-%m-%d"),
            "gender": self.object.gender,
        }
        self.limited_data = {
            "id": 1,
            "first_name": self.object.first_name,
            "last_name": self.object.last_name,
            "sport_id": self.object.sport_id,
            "organization": require(self.object.organization).pk,
        }
        self.update_data = {
            "id": 1,
            "first_name": "John",
            "last_name": "Doe",
            "sport_id": "1234567890",
            "organization": require(self.object.organization).pk,
            "date_of_birth": "1983-02-03",
            "gender": "M",
        }
        self.newdata = {
            "first_name": "John",
            "last_name": "Doe",
            "sport_id": "222222222",
            "organization": require(self.object.organization).pk,
            "date_of_birth": "1983-02-03",
            "gender": "M",
        }
        self.url = "/api/athletes/"
        self.viewset = AthleteViewSet
        self.model = Athlete

    def test_athlete_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_athlete_access_list_filter_medal(self) -> None:
        AthleteInformationFactory.create(athlete=self.object, date_start=date.today(), date_end=date.today())
        self.url = "/api/athletes/?info=unknown"
        response = self._test_list(user=self.user)
        self.assertEqual(len(response.data["results"]), 0)
        self.url = "/api/athletes/?info=Medal"
        response = self._test_list(user=self.user)
        self.assertEqual(len(response.data["results"]), 1)

    def test_athlete_access_object_without_user(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.limited_data:
            self.assertEqual(response.data[key], self.data[key])

    def test_athlete_access_object_with_normal_user(self) -> None:
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.limited_data:
            self.assertEqual(response.data[key], self.data[key])

    def test_athlete_access_past_information_with_normal_user(self) -> None:
        AthleteInformationFactory.create(
            athlete=self.object,
            date_start=(date.today() - timedelta(days=2)),
            date_end=(date.today() - timedelta(days=1)),
        )
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["info"], [])

    @override_settings(LIMIT_ATHLETE_INFORMATION_TO_ACTIVE_SUPERUSER=False)
    def test_athlete_access_past_information_with_superuser(self) -> None:
        AthleteInformationFactory.create(
            athlete=self.object,
            date_start=(date.today() - timedelta(days=2)),
            date_end=(date.today() - timedelta(days=1)),
        )
        response = self._test_access(user=self.superuser)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["info"]), 1)

    def test_athlete_update_without_user(self) -> None:
        response = self._test_update(user=None, data=self.update_data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_athlete_update_with_superuser(self) -> None:
        response = self._test_update(user=self.superuser, data=self.update_data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.update_data:
            if key in ["date_of_birth", "gender"]:
                self.assertNotIn(key, response.data)
            else:
                self.assertEqual(response.data[key], self.update_data[key])

    def test_athlete_update_with_staffruser(self) -> None:
        response = self._test_update(user=self.staff_user, data=self.update_data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.update_data:
            if key in ["date_of_birth", "gender"]:
                self.assertNotIn(key, response.data)
            else:
                self.assertEqual(response.data[key], self.update_data[key])

    def test_athlete_update_with_normal_user(self) -> None:
        response = self._test_update(user=self.user, data=self.update_data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_athlete_create_without_user(self) -> None:
        response = self._test_create(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_athlete_create_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_athlete_create_existing_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_athlete_create_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_athlete_create_existing_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_athlete_create_with_normal_user(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data["detail"].code, "permission_denied")

    def test_athlete_create_external_with_normal_user(self) -> None:
        require(self.object.organization).external = True
        require(self.object.organization).save()
        response = self._test_create(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_athlete_delete_with_user(self) -> None:
        response = self._test_delete(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_athlete_delete_with_superuser(self) -> None:
        response = self._test_delete(user=self.superuser)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_athlete_delete_with_staffuser(self) -> None:
        response = self._test_delete(user=self.staff_user)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class AthleteInformationTestCase(ResultsTestCase[AthleteInformation]):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.sport = SportFactory.create(suomisport_id=2)
        self.user = User.objects.create(username="tester")
        self.staff_user = User.objects.create(username="staffuser", is_staff=True)
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.athlete = AthleteFactory.create()
        self.object = AthleteInformationFactory.create(athlete=self.athlete)
        self.object_private = AthleteInformationFactory.create(athlete=self.athlete, visibility="S")
        self.data = {
            "id": 1,
            "athlete": self.object.athlete.pk,
            "sport": None,
            "type": self.object.type,
            "value": self.object.value,
            "visibility": self.object.visibility,
        }
        self.update_data = {
            "id": 1,
            "athlete": self.object.athlete.pk,
            "sport": self.sport.name,
            "type": self.object.type,
            "value": "Field Champion 2018",
            "visibility": self.object.visibility,
        }
        self.newdata = {
            "athlete": self.object.athlete.pk,
            "sport": self.sport.name,
            "type": self.object.type,
            "value": "Field Champion 2000",
            "visibility": "A",
        }
        self.url = "/api/athleteinformation/"
        self.viewset = AthleteInformationViewSet
        self.model = AthleteInformation

    def test_athlete_information_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_athlete_information_access_object_without_user(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    @override_settings(LIMIT_ATHLETE_INFORMATION_TO_ACTIVE_UNAUTHENTICATED=True)
    def test_athlete_information_access_object_without_date(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    @override_settings(LIMIT_ATHLETE_INFORMATION_TO_ACTIVE_UNAUTHENTICATED=True)
    def test_athlete_information_access_expired_object(self) -> None:
        self.object.date_end = date.today() - timedelta(days=1)
        self.object.save()
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    @override_settings(LIMIT_ATHLETE_INFORMATION_TO_ACTIVE_UNAUTHENTICATED=True)
    def test_athlete_information_access_future_object(self) -> None:
        self.object.date_start = date.today() + timedelta(days=1)
        self.object.save()
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    @override_settings(LIMIT_ATHLETE_INFORMATION_TO_ACTIVE_UNAUTHENTICATED=False)
    def test_athlete_information_access_expired_object_without_limit(self) -> None:
        self.object.date_end = date.today() - timedelta(days=1)
        self.object.save()
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    @override_settings(LIMIT_ATHLETE_INFORMATION_TO_ACTIVE_UNAUTHENTICATED=False)
    def test_athlete_information_access_future_object_without_limit(self) -> None:
        self.object.date_start = date.today() + timedelta(days=1)
        self.object.save()
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_athlete_information_access_object_A(self) -> None:
        self.object.visibility = "A"
        self.object.save()
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_athlete_information_access_object_with_normal_user(self) -> None:
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_athlete_information_access_object_S(self) -> None:
        self.object.visibility = "S"
        self.object.save()
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_athlete_information_access_object_U(self) -> None:
        self.object.visibility = "U"
        self.object.save()
        response = self._test_access(user=self.staff_user)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_athlete_information_update_without_user(self) -> None:
        response = self._test_update(user=None, data=self.update_data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_athlete_information_update_with_superuser(self) -> None:
        response = self._test_update(user=self.superuser, data=self.update_data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_athlete_information_update_with_staff_user(self) -> None:
        response = self._test_update(user=self.staff_user, data=self.update_data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_athlete_information_update_with_normal_user(self) -> None:
        response = self._test_update(user=self.user, data=self.update_data)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_athlete_information_create_without_user(self) -> None:
        response = self._test_create(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_athlete_information_create_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 3)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_athlete_information_create_existing_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_athlete_information_create_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 3)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_athlete_information_create_existing_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_athlete_information_create_with_normal_user(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_athlete_information_delete_with_user(self) -> None:
        response = self._test_delete(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_athlete_information_delete_with_superuser(self) -> None:
        response = self._test_delete(user=self.superuser)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_athlete_information_delete_with_staffuser(self) -> None:
        response = self._test_delete(user=self.staff_user)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class AthleteSerializerPermissionTestCase(TestCase):
    def setUp(self) -> None:
        # The factories write change log entries, which need an existing user.
        User.objects.create(username="logger")

    def _serializer(self, user: User | AnonymousUser) -> AthleteSerializer:
        request = APIRequestFactory().post("/api/athletes/")
        request.user = user
        organization = require(AthleteFactory.create().organization)
        return AthleteSerializer(
            data={
                "first_name": "John",
                "last_name": "Doe",
                "sport_id": "1",
                "organization": organization.pk,
                "date_of_birth": "2000-01-01",
                "gender": "M",
            },
            context={"request": request},
        )

    def test_anonymous_user_raises_not_authenticated(self) -> None:
        with self.assertRaises(NotAuthenticated):
            self._serializer(AnonymousUser()).is_valid()

    def test_permission_error_raises_permission_denied(self) -> None:
        with self.assertRaises(PermissionDenied):
            self._serializer(User.objects.create(username="tester")).is_valid()
