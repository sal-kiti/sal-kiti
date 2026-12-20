from factory import fuzzy
from factory.django import DjangoModelFactory
from factory.faker import Faker

from results.models.organizations import Area, Organization


class AreaFactory(DjangoModelFactory[Area]):
    class Meta:
        model = Area
        django_get_or_create = ("abbreviation",)

    name = Faker("city")
    abbreviation = fuzzy.FuzzyChoice(["Club", "ABC", "Athlete", "Kings", "Queens"])


class OrganizationFactory(DjangoModelFactory[Organization]):
    class Meta:
        model = Organization
        django_get_or_create = ("name",)

    name = Faker("city")
    abbreviation = fuzzy.FuzzyChoice(["Club", "ABC", "Athlete", "Kings", "Queens"])
