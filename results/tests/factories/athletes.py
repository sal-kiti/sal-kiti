import datetime
from random import randint

from django.conf import settings
from factory import fuzzy
from factory.declarations import SubFactory
from factory.django import DjangoModelFactory
from factory.faker import Faker

from results.models.athletes import Athlete, AthleteInformation
from results.tests.factories.organizations import OrganizationFactory


class AthleteFactory(DjangoModelFactory[Athlete]):
    class Meta:
        model = Athlete
        django_get_or_create = ("sport_id",)

    if randint(1, 2) == 1:
        gender = "W"
    else:
        gender = "M"
    if gender == "W":
        first_name = Faker("first_name_female", locale=settings.FAKER_LOCALE)
    else:
        first_name = Faker("first_name_male", locale=settings.FAKER_LOCALE)
    last_name = Faker("last_name", locale=settings.FAKER_LOCALE)
    sport_id = Faker("ean8")
    date_of_birth = fuzzy.FuzzyDate(datetime.date(1950, 1, 1), datetime.date(2010, 1, 1))
    organization = SubFactory(OrganizationFactory)


class AthleteInformationFactory(DjangoModelFactory[AthleteInformation]):
    class Meta:
        model = AthleteInformation

    athlete = SubFactory(AthleteFactory)
    type = "Medal"
    value = "Olympic Gold 2000"
    visibility = "P"
