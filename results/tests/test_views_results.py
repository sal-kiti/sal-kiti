from datetime import date, time
from decimal import Decimal
from unittest import mock

from dateutil.relativedelta import relativedelta
from django.contrib.auth.models import Group, User
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate

from results.models.athletes import Athlete, AthleteInformation
from results.models.categories import CategoryForCompetitionType
from results.models.organizations import Area
from results.models.results import Result, ResultPartial
from results.tests.factories.athletes import AthleteFactory
from results.tests.factories.competitions import CompetitionResultTypeFactory, CompetitionTypeFactory
from results.tests.factories.organizations import OrganizationFactory
from results.tests.factories.results import ResultFactory, ResultPartialFactory
from results.tests.utils import RequestData, ResultsTestCase, require
from results.views.results import ResultList, ResultPartialViewSet, ResultViewSet


class ResultTestCase(ResultsTestCase[Result]):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.user = User.objects.create(username="tester")
        self.group = Group.objects.create(name="testgroup")
        self.organization_user = User.objects.create(username="tester_2")
        self.organization_user.groups.add(self.group)
        self.staff_user = User.objects.create(username="staffuser", is_staff=True)
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.object = ResultFactory.create(
            athlete=AthleteFactory.create(gender="M", date_of_birth=date.today() - relativedelta(years=18))
        )
        require(self.object.competition.organization).group = self.group
        require(self.object.competition.organization).save()
        self.object.competition.level.area_competition = True
        self.object.competition.level.save()
        self.area_group = Group.objects.create(name="AreaGroup")
        self.area = Area.objects.create(name="Area", abbreviation="A", manager=self.area_group)
        require(self.object.competition.organization).areas.add(self.area)
        self.athlete = AthleteFactory.create(gender="M", date_of_birth=date.today() - relativedelta(years=18))
        self.data = {
            "competition": self.object.competition.id,
            "athlete": require(self.object.athlete).id,
            "first_name": require(self.object.athlete).first_name,
            "last_name": require(self.object.athlete).last_name,
            "organization": require(self.object.organization).id,
            "category": self.object.category.id,
            "elimination_category": require(self.object.elimination_category).id,
            "result": self.object.result,
            "result_code": self.object.result_code,
            "decimals": self.object.decimals,
            "position": self.object.position,
            "approved": self.object.approved,
        }
        self.newdata = {
            "competition": self.object.competition.id,
            "athlete": self.athlete.id,
            "first_name": "John",
            "last_name": "Doe",
            "organization": require(self.object.organization).id,
            "category": self.object.category.id,
            "elimination_category": require(self.object.elimination_category).id,
            "result": None,
            "result_code": "DNF",
            "decimals": 0,
            "position": None,
            "approved": False,
        }
        self.competition_result_type = CompetitionResultTypeFactory.create(
            competition_type=self.object.competition.type
        )
        self.url = "/api/results/"
        self.viewset = ResultViewSet
        self.model = Result

    def test_result_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def _test_access_not_public(self, user: User | None) -> Response:
        self.object.public = False
        self.object.save()
        return self._test_access(user)

    def _test_create(self, user: User | None, data: RequestData, locked: bool = True) -> Response:
        if not locked:
            self.object.competition.locked = False
            self.object.competition.save()
        request = self.factory.post(self.url, data)
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"post": "create"})
        return view(request)

    def _test_delete(self, user: User | None, locked: bool = True) -> Response:
        if not locked:
            self.object.competition.locked = False
            self.object.competition.save()
        request = self.factory.delete(self.url + "1/")
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"delete": "destroy"})
        return view(request, pk=1)

    def _test_update(self, user: User | None, data: RequestData, locked: bool = True) -> Response:
        if not locked:
            self.object.competition.locked = False
            self.object.competition.save()
        request = self.factory.put(self.url + "1/", data)
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"put": "update"})
        return view(request, pk=1)

    def _create_category_limit(self) -> None:
        CategoryForCompetitionType.objects.create(
            category=self.object.category,
            type=self.object.competition.type,
            max_result=int(require(self.object.competition.type.max_result) - 1),
            min_result=int(require(self.object.competition.type.min_result) + 1),
        )

    def test_result_access_object_without_user(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            if key == "result":
                self.assertEqual(response.data[key], str(self.data[key]))
            else:
                self.assertEqual(response.data[key], self.data[key])

    def test_result_access_object_with_normal_user(self) -> None:
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            if key == "result":
                self.assertEqual(response.data[key], str(self.data[key]))
            else:
                self.assertEqual(response.data[key], self.data[key])

    def test_result_access_not_public(self) -> None:
        response = self._test_access_not_public(user=None)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_result_access_not_public_normal_user(self) -> None:
        response = self._test_access_not_public(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_result_access_not_public_organization_user(self) -> None:
        response = self._test_access_not_public(user=self.organization_user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_result_access_not_public_sports_manager(self) -> None:
        self.user.groups.add(require(require(self.object.competition.type.sport).manager))
        response = self._test_access_not_public(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_result_access_not_public_area_manager(self) -> None:
        self.user.groups.add(self.area_group)
        response = self._test_access_not_public(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_result_access_not_public_staff(self) -> None:
        response = self._test_access_not_public(user=self.staff_user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_result_update_without_user(self) -> None:
        response = self._test_update(user=None, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_result_update_with_superuser(self) -> None:
        response = self._test_update(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_result_update_with_staffruser(self) -> None:
        response = self._test_update(user=self.staff_user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_result_update_with_organizational_user(self) -> None:
        self.object.approved = False
        self.object.save()
        response = self._test_update(user=self.organization_user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_result_update_with_organizational_user_locked(self) -> None:
        response = self._test_update(user=self.organization_user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_update_with_normal_user(self) -> None:
        response = self._test_update(user=self.user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_update_with_sport_manager_locked(self) -> None:
        self.user.groups.add(require(require(self.object.competition.type.sport).manager))
        response = self._test_update(user=self.user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_update_with_sport_manager(self) -> None:
        self.user.groups.add(require(require(self.object.competition.type.sport).manager))
        response = self._test_update(user=self.user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_result_update_without_sport_with_normal_user(self) -> None:
        self.object.competition.type.sport = None
        self.object.competition.type.save()
        response = self._test_update(user=self.user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_update_competition_without_organization_with_normal_user(self) -> None:
        self.object.competition.organization = None
        self.object.competition.save()
        response = self._test_update(user=self.user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_create_in_competition_without_organization_with_organization_user(self) -> None:
        self.object.competition.organization = None
        self.object.competition.save()
        response = self._test_create(user=self.organization_user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_patch_personal_result_without_athlete_with_staff_user(self) -> None:
        self.object.athlete = None
        self.object.save()
        request = self.factory.patch(self.url + str(self.object.pk) + "/", {"result": 100})
        force_authenticate(request, user=self.staff_user)
        response = self.viewset.as_view(actions={"patch": "partial_update"})(request, pk=self.object.pk)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["non_field_errors"][0], "Missing athletes.")

    def test_result_create_without_user(self) -> None:
        response = self._test_create(user=None, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_result_create_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_result_create_with_superuser_dry_run(self) -> None:
        data = self.newdata
        data.update({"dry_run": True})
        response = self._test_create(user=self.superuser, data=data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 1)

    def test_result_create_existing_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_result_create_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            self.assertEqual(response.data[key], self.newdata[key])

    def test_result_create_with_staff_user_locked_competition(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_result_create_with_staff_user_not_locked_competition(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_no_permission_to_create_result_with_sport_manager(self) -> None:
        self.user.groups.add(require(require(self.object.competition.type.sport).manager))
        response = self._test_create(user=self.user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_create_existing_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_result_create_with_organization_user(self) -> None:
        response = self._test_create(user=self.organization_user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_create_with_organization_user_not_locked_competition(self) -> None:
        response = self._test_create(user=self.organization_user, data=self.newdata, locked=False)
        self.assertTrue(response.data["public"])
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    @override_settings(AUTO_PUBLISH_RESULTS=False)
    def test_result_create_with_organization_user_without_auto_publish(self) -> None:
        response = self._test_create(user=self.organization_user, data=self.newdata, locked=False)
        self.assertFalse(response.data["public"])
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_result_create_with_organization_user_requiring_approval(self) -> None:
        self.object.competition.level.require_approval = True
        self.object.competition.level.save()
        response = self._test_create(user=self.organization_user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_create_with_organization_user_requiring_approval_and_approved(self) -> None:
        self.object.competition.level.require_approval = True
        self.object.competition.level.save()
        self.object.competition.approved = True
        self.object.competition.save()
        response = self._test_create(user=self.organization_user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_result_unapprove_with_organizational_user(self) -> None:
        data = self.data.copy()
        data["approved"] = False
        response = self._test_update(user=self.organization_user, data=data, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_create_approved_with_organization_user(self) -> None:
        data = self.newdata.copy()
        data["approved"] = True
        response = self._test_create(user=self.organization_user, data=data, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data["detail"], "No permission to approve results.")

    def test_result_update_approved_non_area_result_with_area_user(self) -> None:
        require(self.object.competition.organization).areas.add(self.area)
        self.user.groups.add(self.area_group)
        self.object.competition.level.area_competition = False
        self.object.competition.level.save()
        response = self._test_update(user=self.user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data["detail"], "No permission to change approved results.")

    def test_result_unapprove_with_staff_user(self) -> None:
        data = self.data.copy()
        data["approved"] = False
        response = self._test_update(user=self.staff_user, data=data, locked=False)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_result_approve_unpublished_with_staff_user(self) -> None:
        self.object.approved = False
        self.object.public = False
        self.object.save()
        data = self.data.copy()
        data["approved"] = True
        response = self._test_update(user=self.staff_user, data=data, locked=False)
        self.assertIn("Cannot approve non-published result", response.data["non_field_errors"][0])
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def _test_area_approve(self, data: RequestData | None = None) -> Response:
        self.object.competition.locked = False
        self.object.competition.save()
        self.object.approved = False
        self.object.save()
        if data is None:
            data = {"approved": True}
        require(self.object.organization).areas.add(self.area)
        request = self.factory.put(self.url + str(self.object.pk) + "/", data)
        force_authenticate(request, user=self.user)
        view = self.viewset.as_view(actions={"put": "partial_update"})
        return view(request, pk=self.object.pk)

    def test_result_approve_area_result_with_normal_user(self) -> None:
        response = self._test_area_approve()
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.object.refresh_from_db()
        self.assertFalse(self.object.approved)

    def test_result_approve_area_result_with_area_user(self) -> None:
        self.user.groups.add(self.area_group)
        response = self._test_area_approve()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.object.refresh_from_db()
        self.assertTrue(self.object.approved)

    def test_result_create_with_normal_user(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_create_with_normal_user_not_locked_competition(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_create_too_high(self) -> None:
        self.data["athlete"] = self.athlete.pk
        self.data["result"] = Decimal(require(self.object.competition.type.max_result) + 1)
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_result_create_max_result(self) -> None:
        self.data["athlete"] = self.athlete.pk
        self.data["result"] = Decimal(require(self.object.competition.type.max_result))
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_result_create_too_low(self) -> None:
        self.data["athlete"] = self.athlete.pk
        self.data["result"] = Decimal(require(self.object.competition.type.min_result) - 1)
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_result_create_min_result(self) -> None:
        self.data["athlete"] = self.athlete.pk
        self.data["result"] = Decimal(require(self.object.competition.type.min_result))
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_result_create_too_high_with_category_limit(self) -> None:
        self._create_category_limit()
        self.data["athlete"] = self.athlete.pk
        self.data["result"] = Decimal(require(self.object.competition.type.max_result))
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_result_create_max_result_with_category_limit(self) -> None:
        self._create_category_limit()
        self.data["athlete"] = self.athlete.pk
        self.data["result"] = Decimal(require(self.object.competition.type.max_result) - 1)
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_result_create_too_low_with_category_limit(self) -> None:
        self._create_category_limit()
        self.data["athlete"] = self.athlete.pk
        self.data["result"] = Decimal(require(self.object.competition.type.min_result))
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_result_create_min_result_with_category_limit(self) -> None:
        self._create_category_limit()
        self.data["athlete"] = self.athlete.pk
        self.data["result"] = Decimal(require(self.object.competition.type.min_result) + 1)
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_result_create_incorrect_gender(self) -> None:
        athlete_gender = AthleteFactory.create(gender="W", date_of_birth=date.today() - relativedelta(years=18))
        self.data["athlete"] = athlete_gender.pk
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.data["non_field_errors"][0], "Athlete's gender is not allowed for this category.")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_result_create_too_young(self) -> None:
        athlete_young = AthleteFactory.create(gender="M", date_of_birth=date.today() - relativedelta(years=16))
        self.data["athlete"] = athlete_young.pk
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.data["non_field_errors"][0], "Athlete is too young for this category.")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_result_create_too_young_exact_limit(self) -> None:
        self.object.category.age_exact = True
        self.object.category.save()
        athlete_young = AthleteFactory.create(
            gender="M", date_of_birth=date.today() - relativedelta(years=17) + relativedelta(days=1)
        )
        self.data["athlete"] = athlete_young.pk
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.data["non_field_errors"][0], "Athlete is too young for this category.")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_result_create_old_enough_exact_limit(self) -> None:
        self.object.category.age_exact = True
        self.object.category.save()
        athlete_young = AthleteFactory.create(gender="M", date_of_birth=date.today() - relativedelta(years=17))
        self.data["athlete"] = athlete_young.pk
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_result_create_too_old(self) -> None:
        athlete_old = AthleteFactory.create(gender="M", date_of_birth=date.today() - relativedelta(years=21))
        self.data["athlete"] = athlete_old.pk
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.data["non_field_errors"][0], "Athlete is too old for this category.")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_result_create_too_old_exact_limit(self) -> None:
        self.object.category.age_exact = True
        self.object.category.save()
        athlete_old = AthleteFactory.create(gender="M", date_of_birth=date.today() - relativedelta(years=20))
        self.data["athlete"] = athlete_old.pk
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.data["non_field_errors"][0], "Athlete is too old for this category.")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_result_create_young_enough_exact_limit(self) -> None:
        self.object.category.age_exact = True
        self.object.category.save()
        athlete_old = AthleteFactory.create(
            gender="M", date_of_birth=date.today() - relativedelta(years=20) + relativedelta(days=1)
        )
        self.data["athlete"] = athlete_old.pk
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_result_create_category_now_allowed(self) -> None:
        CategoryForCompetitionType.objects.create(
            category=self.object.category, type=self.object.competition.type, disallow=True
        )
        self.data["athlete"] = self.athlete.pk
        self.data["result"] = Decimal(require(self.object.competition.type.max_result))
        response = self._test_create(user=self.staff_user, data=self.data, locked=False)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn(response.data["non_field_errors"][0], "Category is not allowed for this competition type.")

    @override_settings(CHECK_COMPETITION_REQUIREMENTS=True)
    def test_result_create_without_type_requirement(self) -> None:
        self.data["athlete"] = self.athlete.pk
        self.object.competition.type.requirements = "licence"
        self.object.competition.type.save()
        response = self._test_create(user=self.staff_user, data=self.data, locked=False)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn(response.data["non_field_errors"][0], "Missing requirement: licence.")

    @override_settings(CHECK_COMPETITION_REQUIREMENTS=True)
    def test_result_create_requirement_for_athlete_without_organization(self) -> None:
        self.athlete.organization = None
        self.athlete.save()
        self.data["athlete"] = self.athlete.pk
        self.object.competition.type.requirements = "licence"
        self.object.competition.type.save()
        response = self._test_create(user=self.staff_user, data=self.data, locked=False)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["non_field_errors"][0], "Missing requirement: licence.")

    @override_settings(CHECK_COMPETITION_REQUIREMENTS=True)
    def test_result_create_missing_requirement_message_is_translatable(self) -> None:
        """Look up the message template, not the formatted text, so it can be translated."""
        self.data["athlete"] = self.athlete.pk
        self.object.competition.type.requirements = "licence"
        self.object.competition.type.save()
        with mock.patch("results.serializers.results._", side_effect=lambda message: message) as gettext:
            response = self._test_create(user=self.staff_user, data=self.data, locked=False)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        gettext.assert_any_call("Missing requirement: %s.")
        self.assertEqual(response.data["non_field_errors"][0], "Missing requirement: licence.")

    @override_settings(CHECK_COMPETITION_REQUIREMENTS=True)
    def test_result_create_with_type_requirement(self) -> None:
        self.data["athlete"] = self.athlete.pk
        self.object.competition.type.requirements = "licence"
        self.object.competition.type.save()
        AthleteInformation.objects.create(
            athlete=self.athlete,
            type="licence",
            value="ok",
            date_start=self.object.competition.date_start,
            date_end=self.object.competition.date_end,
        )
        response = self._test_create(user=self.staff_user, data=self.data, locked=False)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    @override_settings(CHECK_COMPETITION_REQUIREMENTS=True)
    def test_result_create_without_level_requirement(self) -> None:
        self.data["athlete"] = self.athlete.pk
        self.object.competition.level.requirements = "licence"
        self.object.competition.level.save()
        response = self._test_create(user=self.staff_user, data=self.data, locked=False)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn(response.data["non_field_errors"][0], "Missing requirement: licence.")

    @override_settings(CHECK_COMPETITION_REQUIREMENTS=True)
    def test_result_create_with_level_requirement(self) -> None:
        self.data["athlete"] = self.athlete.pk
        self.object.competition.level.requirements = "licence"
        self.object.competition.level.save()
        AthleteInformation.objects.create(
            athlete=self.athlete,
            type="licence",
            value="ok",
            date_start=self.object.competition.date_start,
            date_end=self.object.competition.date_end,
        )
        response = self._test_create(user=self.staff_user, data=self.data, locked=False)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_result_delete_with_user(self) -> None:
        response = self._test_delete(user=self.user, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_delete_with_organization_user(self) -> None:
        self.object.approved = False
        self.object.save()
        response = self._test_delete(user=self.organization_user, locked=False)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_result_delete_with_organization_user_locked(self) -> None:
        self.object.approved = False
        self.object.save()
        response = self._test_delete(user=self.organization_user, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_delete_approved_with_organization_user(self) -> None:
        self.object.approved = True
        self.object.save()
        response = self._test_delete(user=self.organization_user, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_delete_with_sport_manager_locked(self) -> None:
        self.user.groups.add(require(require(self.object.competition.type.sport).manager))
        response = self._test_delete(user=self.user, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_result_delete_with_sport_manager(self) -> None:
        self.user.groups.add(require(require(self.object.competition.type.sport).manager))
        response = self._test_delete(user=self.user, locked=False)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_result_delete_with_superuser(self) -> None:
        response = self._test_delete(user=self.superuser, locked=True)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_result_recursive_delete_with_superuser(self) -> None:
        competition_result_type = CompetitionResultTypeFactory.create(competition_type=self.object.competition.type)
        partial = ResultPartialFactory.create(result=self.object, type=competition_result_type).pk
        response = self._test_delete(user=self.superuser, locked=True)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(ResultPartial.objects.filter(pk=partial).count(), 0)

    def test_result_delete_with_staffuser(self) -> None:
        response = self._test_delete(user=self.staff_user, locked=True)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_result_update_with_partial_result(self) -> None:
        self.newdata["partial"] = [
            {"order": 1, "type": self.competition_result_type.pk, "value": Decimal("10.000"), "decimals": 0}
        ]
        response = self._test_update(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["partial"]), 1)

    def test_result_update_with_partial_change_result(self) -> None:
        self.test_result_update_with_partial_result()
        self.newdata["partial"] = [
            {"order": 1, "type": self.competition_result_type.pk, "value": Decimal("15.000"), "decimals": 0}
        ]
        response = self._test_update(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(len(response.data["partial"]), 1)
        self.assertEqual(response.data["partial"][0]["value"], "15.000")

    def test_result_update_with_partial_change_result_too_high(self) -> None:
        self.test_result_update_with_partial_result()
        self.newdata["partial"] = [{"order": 1, "type": self.competition_result_type.pk, "value": 550, "decimals": 0}]
        response = self._test_update(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.data["non_field_errors"][0], "A result is too high.")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_result_update_with_partial_delete_result(self) -> None:
        self.test_result_update_with_partial_result()
        self.newdata["partial"] = []
        response = self._test_update(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(len(response.data["partial"]), 0)

    def test_result_create_with_team_result(self) -> None:
        team_members = [
            self.athlete.pk,
            AthleteFactory.create(gender="M", date_of_birth=date.today() - relativedelta(years=19)).pk,
            AthleteFactory.create(gender="M", date_of_birth=date.today() - relativedelta(years=20)).pk,
        ]
        self.newdata["athlete"] = None
        self.newdata["team_members"] = team_members
        self.newdata["team"] = True
        response = self._test_create(user=self.superuser, data=self.newdata, locked=False)
        self.assertEqual(len(response.data["team_members"]), 3)


class PartialResultTestCase(ResultsTestCase[ResultPartial]):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.user = User.objects.create(username="tester")
        self.group = Group.objects.create(name="testgroup")
        self.organization_user = User.objects.create(username="tester_2")
        self.organization_user.groups.add(self.group)
        self.staff_user = User.objects.create(username="staffuser", is_staff=True)
        self.superuser = User.objects.create(username="superuser", is_superuser=True)
        self.result = ResultFactory.create()
        self.competition_result_type = CompetitionResultTypeFactory.create(
            competition_type=self.result.competition.type
        )
        # An explicit abbreviation keeps this type distinct: the factory default is a random currency code
        # with get_or_create, which can return the competition's own type.
        self.incorrect_competition_result_type = CompetitionResultTypeFactory.create(
            abbreviation="part", competition_type=CompetitionTypeFactory.create(abbreviation="incorrect")
        )
        self.object = ResultPartialFactory.create(result=self.result, type=self.competition_result_type)
        require(self.result.competition.organization).group = self.group
        require(self.result.competition.organization).save()
        self.data = {
            "result": self.object.result.id,
            "type": self.object.type.id,
            "order": self.object.order,
            "value": self.object.value,
        }
        self.newdata = {
            "result": self.object.result.id,
            "type": self.object.type.id,
            "order": 2,
            "value": Decimal("10.000"),
        }
        self.url = "/api/resultpartials/"
        self.viewset = ResultPartialViewSet
        self.model = ResultPartial

    def test_partial_result_access_list(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def _test_create(self, user: User | None, data: RequestData, locked: bool = True) -> Response:
        if not locked:
            self.object.result.competition.locked = False
            self.object.result.competition.save()
        request = self.factory.post(self.url, data)
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"post": "create"})
        return view(request)

    def _test_delete(self, user: User | None, locked: bool = True) -> Response:
        if not locked:
            self.object.result.competition.locked = False
            self.object.result.competition.save()
        request = self.factory.delete(self.url + "1/")
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"delete": "destroy"})
        return view(request, pk=1)

    def _test_update(self, user: User | None, data: RequestData, locked: bool = True) -> Response:
        if not locked:
            self.object.result.competition.locked = False
            self.object.result.competition.save()
        request = self.factory.put(self.url + "1/", data)
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"put": "update"})
        return view(request, pk=1)

    def test_partial_result_access_object_without_user(self) -> None:
        response = self._test_access(user=None)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            if key in ["value"]:
                self.assertEqual(response.data[key], str(self.data[key]))
            else:
                self.assertEqual(response.data[key], self.data[key])

    def test_partial_result_access_object_with_normal_user(self) -> None:
        response = self._test_access(user=self.user)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for key in self.data:
            if key in ["value"]:
                self.assertEqual(response.data[key], str(self.data[key]))
            else:
                self.assertEqual(response.data[key], self.data[key])

    def test_partial_result_update_without_user(self) -> None:
        response = self._test_update(user=None, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_partial_result_update_with_superuser(self) -> None:
        response = self._test_update(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_partial_result_update_with_staffuser(self) -> None:
        response = self._test_update(user=self.staff_user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_partial_result_update_with_organizational_user(self) -> None:
        self.object.result.approved = False
        self.object.result.save()
        response = self._test_update(user=self.organization_user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_partial_result_update_with_organizational_user_locked(self) -> None:
        response = self._test_update(user=self.organization_user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def _make_area_manager(self, area_competition: bool) -> None:
        area_group = Group.objects.create(name="AreaGroup")
        area = Area.objects.create(name="Area", abbreviation="A", manager=area_group)
        require(self.object.result.competition.organization).areas.add(area)
        self.object.result.competition.level.area_competition = area_competition
        self.object.result.competition.level.save()
        self.user.groups.add(area_group)

    def test_partial_result_update_approved_area_result_with_area_user(self) -> None:
        self._make_area_manager(area_competition=True)
        response = self._test_update(user=self.user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_partial_result_update_approved_non_area_result_with_area_user(self) -> None:
        self._make_area_manager(area_competition=False)
        response = self._test_update(user=self.user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_partial_result_update_without_sport_with_normal_user(self) -> None:
        self.object.result.competition.type.sport = None
        self.object.result.competition.type.save()
        response = self._test_update(user=self.user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_partial_result_update_with_normal_user(self) -> None:
        response = self._test_update(user=self.user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_partial_result_create_without_user(self) -> None:
        response = self._test_create(user=None, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_partial_result_create_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            if key in ["value"]:
                self.assertEqual(response.data[key], str(self.newdata[key]))
            else:
                self.assertEqual(response.data[key], self.newdata[key])

    def test_partial_result_create_existing_with_superuser(self) -> None:
        response = self._test_create(user=self.superuser, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_partial_result_create_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.model.objects.all().count(), 2)
        for key in self.newdata:
            if key in ["value"]:
                self.assertEqual(response.data[key], str(self.newdata[key]))
            else:
                self.assertEqual(response.data[key], self.newdata[key])

    def test_partial_result_create_with_staff_user_locked_competition(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_partial_result_create_with_staff_user_not_locked_competition(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_partial_result_create_existing_with_staffuser(self) -> None:
        response = self._test_create(user=self.staff_user, data=self.data, locked=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_partial_result_create_with_organization_user(self) -> None:
        response = self._test_create(user=self.organization_user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_partial_result_create_with_organization_user_not_locked_competition(self) -> None:
        self.object.result.approved = False
        self.object.result.save()
        response = self._test_create(user=self.organization_user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_partialresult_text_value(self) -> None:
        data = {"result": self.object.result.id, "type": self.object.type.id, "order": 2, "text": "Text result value"}
        response = self._test_create(user=self.staff_user, data=data, locked=False)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["text"], "Text result value")
        self.assertEqual(response.data["value"], None)

    def test_partialresult_time_value(self) -> None:
        data = {
            "result": self.object.result.id,
            "type": self.object.type.id,
            "order": 2,
            "time": time(hour=14, minute=20, second=29).isoformat(),
        }
        response = self._test_create(user=self.staff_user, data=data, locked=False)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["time"], "14:20:29")

    def test_partial_result_create_with_normal_user(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_partial_result_create_with_normal_user_not_locked_competition(self) -> None:
        response = self._test_create(user=self.user, data=self.newdata, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_partial_result_delete_with_user(self) -> None:
        response = self._test_delete(user=self.user, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_partial_result_delete_with_organization_user(self) -> None:
        self.object.result.approved = False
        self.object.result.save()
        response = self._test_delete(user=self.organization_user, locked=False)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_partial_result_delete_with_organization_user_locked(self) -> None:
        self.object.result.approved = False
        self.object.result.save()
        response = self._test_delete(user=self.organization_user, locked=True)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_partial_result_delete_approved_with_organization_user(self) -> None:
        self.object.result.approved = True
        self.object.result.save()
        response = self._test_delete(user=self.organization_user, locked=False)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_partial_result_delete_with_superuser(self) -> None:
        response = self._test_delete(user=self.superuser, locked=True)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_partial_result_delete_with_staffuser(self) -> None:
        response = self._test_delete(user=self.staff_user, locked=True)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_partial_result_create_with_incorrect_type(self) -> None:
        self.newdata["type"] = self.incorrect_competition_result_type.pk
        response = self._test_create(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_partial_result_create_too_high(self) -> None:
        self.newdata["value"] = Decimal(require(self.competition_result_type.max_result) + 1)
        response = self._test_create(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_partial_result_create_max_result(self) -> None:
        self.newdata["value"] = Decimal(require(self.competition_result_type.max_result))
        response = self._test_create(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_partial_result_create_too_high_team(self) -> None:
        self.object.result.category.team = True
        self.object.result.category.team_size = 3
        self.object.result.category.save()
        self.newdata["value"] = Decimal(require(self.competition_result_type.max_result) * 3 + 1)
        response = self._test_create(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_partial_result_create_max_result_team(self) -> None:
        self.object.result.category.team = True
        self.object.result.category.team_size = 3
        self.object.result.category.save()
        self.newdata["value"] = Decimal(require(self.competition_result_type.max_result) * 3)
        response = self._test_create(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_partial_result_create_too_low(self) -> None:
        self.newdata["value"] = Decimal(require(self.competition_result_type.min_result) - 1)
        response = self._test_create(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_partial_result_create_min_result(self) -> None:
        self.newdata["value"] = Decimal(require(self.competition_result_type.min_result))
        response = self._test_create(user=self.superuser, data=self.newdata, locked=True)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class ResultListTestCase(TestCase):
    def setUp(self) -> None:
        self.user = User.objects.create(username="tester")
        self.factory = APIRequestFactory()
        self.result = ResultFactory.create(
            athlete=AthleteFactory.create(gender="M", date_of_birth=date.today() - relativedelta(years=18))
        )
        self.result2 = ResultFactory.create(athlete=self.result.athlete)
        self.result3 = ResultFactory.create(athlete=AthleteFactory.create(gender="W"))
        self.url = "/api/resultlist/"
        self.viewset = ResultList
        self.model = Result

    def test_result_list_access(self) -> None:
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 3)

    def test_result_list_access_not_published_result(self) -> None:
        self.result.public = False
        self.result.save()
        request = self.factory.get(self.url)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 2)

    @override_settings(GENDER_IN_RESULT_LIST_FILTERING=[])
    def test_result_gender_filtering_disabled(self) -> None:
        params: dict[str, str | int] = {
            "sport": require(self.result.competition.type.sport).pk,
            "gender": "W",
        }
        request = self.factory.get(self.url, params)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 3)

    def _get_grouped(self, user: User | None = None, **params: str | int) -> Response:
        request = self.factory.get(self.url, params)
        force_authenticate(request, user=user)
        return self.viewset.as_view(actions={"get": "list"})(request)

    def _create_results(self, athlete_values: dict[str, list[str]]) -> dict[str, int]:
        """Create results for new athletes, each in its own competition, and return the athlete ids by name."""
        athletes = {}
        for name, values in athlete_values.items():
            athlete = AthleteFactory.create(last_name=name)
            athletes[name] = athlete.pk
            for value in values:
                ResultFactory.create(athlete=athlete, result=Decimal(value))
        return athletes

    def test_result_grouping_sums_best_results_by_athlete(self) -> None:
        Result.objects.all().delete()
        athletes = self._create_results(
            {"A": ["100.000", "300.000", "200.000"], "B": ["400.000", "50.000"], "C": ["150.000"]}
        )
        response = self._get_grouped(group_results=2)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        rows = [(row["athlete"]["id"], row["result"]) for row in response.data["results"]]
        self.assertEqual(rows, [(athletes["A"], "500.000"), (athletes["B"], "450.000"), (athletes["C"], "150.000")])

    def test_result_grouping_with_one_result(self) -> None:
        Result.objects.all().delete()
        athletes = self._create_results({"A": ["100.000", "300.000"], "B": ["200.000"]})
        response = self._get_grouped(group_results=1)
        rows = [(row["athlete"]["id"], row["result"]) for row in response.data["results"]]
        self.assertEqual(rows, [(athletes["A"], "300.000"), (athletes["B"], "200.000")])

    def test_result_grouping_applies_filters(self) -> None:
        Result.objects.all().delete()
        athletes = self._create_results({"A": ["100.000", "300.000"], "B": ["200.000"]})
        Result.objects.filter(athlete=athletes["A"], result=Decimal("300.000")).update(public=False)
        ResultFactory.create(
            athlete=AthleteFactory.create(),
            competition=self.result.competition,
            organization=OrganizationFactory.create(abbreviation="ext", external=True),
            result=Decimal("999.000"),
        )
        response = self._get_grouped(group_results=2)
        rows = [(row["athlete"]["id"], row["result"]) for row in response.data["results"]]
        self.assertEqual(rows, [(athletes["B"], "200.000"), (athletes["A"], "100.000")])

    def test_result_grouping_excludes_team_results(self) -> None:
        Result.objects.all().delete()
        athletes = self._create_results({"A": ["100.000"]})
        ResultFactory.create(athlete=None, team=True, competition=self.result.competition, result=Decimal("900.000"))
        response = self._get_grouped(group_results=2)
        rows = [(row["athlete"]["id"], row["result"]) for row in response.data["results"]]
        self.assertEqual(rows, [(athletes["A"], "100.000")])

    def test_result_grouping_excludes_personal_results_without_athlete(self) -> None:
        Result.objects.all().delete()
        athletes = self._create_results({"A": ["100.000"]})
        ResultFactory.create(athlete=None, result=Decimal("900.000"))
        response = self._get_grouped(group_results=2)
        rows = [(row["athlete"]["id"], row["result"]) for row in response.data["results"]]
        self.assertEqual(rows, [(athletes["A"], "100.000")])

    def test_result_grouping_ignores_missing_result_values(self) -> None:
        Result.objects.all().delete()
        athletes = self._create_results({"A": ["100.000", "200.000"]})
        ResultFactory.create(athlete=Athlete.objects.get(pk=athletes["A"]), result=None)
        self.assertEqual(Result.objects.filter(athlete=athletes["A"], result=None).count(), 1)
        response = self._get_grouped(group_results=2)
        rows = [(row["athlete"]["id"], row["result"]) for row in response.data["results"]]
        self.assertEqual(rows, [(athletes["A"], "300.000")])

    def test_result_grouping_with_invalid_value_is_not_grouped(self) -> None:
        response = self._get_grouped(group_results="x")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 3)

    @override_settings(GENDER_IN_RESULT_LIST_FILTERING=["M", "W"])
    def test_result_grouping(self) -> None:
        params: dict[str, str | int] = {
            "sport": require(self.result.competition.type.sport).pk,
            "group_results": 2,
            "gender": "M",
            "start": self.result.competition.date_start.isoformat(),
        }
        request = self.factory.get(self.url, params)
        view = self.viewset.as_view(actions={"get": "list"})
        response = view(request)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(
            response.data["results"][0]["result"], str(require(self.result.result) + require(self.result2.result))
        )
