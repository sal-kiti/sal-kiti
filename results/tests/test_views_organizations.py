from django.contrib.auth.models import Group, User
from rest_framework import status
from rest_framework.test import APIRequestFactory

from results.models.organizations import Area, Organization
from results.tests.factories.organizations import AreaFactory, OrganizationFactory
from results.tests.utils import ResultsTestCase
from results.views.organizations import AreaViewSet, OrganizationViewSet


class OrganizationTestCase(ResultsTestCase[Organization]):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.user = User.objects.create(username="tester")
        self.staff_user = User.objects.create(username="staffuser", is_staff=True)
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.object = OrganizationFactory.create()
        self.data = {"name": self.object.name, "abbreviation": self.object.abbreviation}
        self.newdata = {"name": "Club Zero", "abbreviation": "Zero"}
        self.url = "/api/organizations/"
        self.viewset = OrganizationViewSet
        self.model = Organization

    def test_organization_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_organization_access_list_own(self) -> None:
        new_org = OrganizationFactory.create(name="new org")
        response = self._test_list(user=self.user)
        self.assertEqual(len(response.data["results"]), 2)
        self.url = "/api/organizations/?own=true"
        response = self._test_list(user=self.user)
        self.assertEqual(len(response.data["results"]), 0)
        group, _ = Group.objects.get_or_create(name="club_" + self.object.abbreviation + "_" + str(self.object.pk))
        self.user.groups.add(group)
        response = self._test_list(user=self.user)
        self.assertEqual(len(response.data["results"]), 1)
        area_group = Group.objects.create(name="area_manager")
        area = AreaFactory.create(name="new area", manager=area_group)
        new_org.areas.add(area)
        self.user.groups.add(area_group)
        OrganizationFactory.create(name="newer org")
        response = self._test_list(user=self.user)
        self.assertEqual(len(response.data["results"]), 2)

    def test_organization_access_object_without_user(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_organization_access_object_with_normal_user(self) -> None:
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_organization_update_without_user(self) -> None:
        response = self._test_update(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_organization_update_with_superuser(self) -> None:
        response = self._test_update(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_organization_update_with_staffruser(self) -> None:
        response = self._test_update(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_organization_update_with_normal_user(self) -> None:
        response = self._test_update(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_organization_create_without_user(self) -> None:
        response = self._test_create(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_organization_create_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_organization_group_is_created(self) -> None:
        self.assertEqual(Group.objects.all().count(), 1)
        self._test_create(user=self.superuser, data=self.newdata)
        self.assertEqual(Group.objects.all().count(), 2)
        self.assertEqual(Group.objects.get(id=2).name, "club_Zero_2")
        self.assertEqual(Group.objects.get(id=2).organization.name, "Club Zero")

    def test_organization_create_existing_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_organization_create_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_organization_create_existing_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_organization_create_with_normal_user(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_organization_delete_with_user(self) -> None:
        response = self._test_delete(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_organization_delete_with_superuser(self) -> None:
        response = self._test_delete(user=self.superuser)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_organization_delete_with_staffuser(self) -> None:
        response = self._test_delete(user=self.staff_user)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class AreaTestCase(ResultsTestCase[Area]):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.user = User.objects.create(username="tester")
        self.staff_user = User.objects.create(username="staffuser", is_staff=True)
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.object = AreaFactory.create()
        self.data = {"name": self.object.name, "abbreviation": self.object.abbreviation}
        self.newdata = {"name": "Area Zero", "abbreviation": "AZ"}
        self.url = "/api/area/"
        self.viewset = AreaViewSet
        self.model = Area

    def test_area_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_area_access_object_without_user(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_area_access_object_with_normal_user(self) -> None:
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            self.assertEqual(response.data[key], self.data[key])

    def test_area_update_without_user(self) -> None:
        response = self._test_update(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_area_update_with_superuser(self) -> None:
        response = self._test_update(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_area_update_with_staffruser(self) -> None:
        response = self._test_update(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_area_update_with_normal_user(self) -> None:
        response = self._test_update(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_area_create_without_user(self) -> None:
        response = self._test_create(user=None, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_area_create_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_area_create_existing_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_area_create_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_area_create_existing_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_area_create_with_normal_user(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_area_group_is_created(self) -> None:
        self.assertEqual(Group.objects.all().count(), 1)
        self._test_create(user=self.superuser, data=self.newdata)
        self.assertEqual(Group.objects.all().count(), 2)
        self.assertEqual(Group.objects.get(id=2).name, "area_AZ")
        self.assertEqual(Group.objects.get(id=2).area.name, "Area Zero")

    def test_area_delete_with_user(self) -> None:
        response = self._test_delete(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_area_delete_with_superuser(self) -> None:
        response = self._test_delete(user=self.superuser)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_area_delete_with_staffuser(self) -> None:
        response = self._test_delete(user=self.staff_user)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
