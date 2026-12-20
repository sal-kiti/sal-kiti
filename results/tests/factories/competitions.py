import datetime
from decimal import Decimal

from django.conf import settings
from factory.declarations import SubFactory
from factory.django import DjangoModelFactory
from factory.faker import Faker

from results.models.competitions import (
    Competition,
    CompetitionLayout,
    CompetitionLevel,
    CompetitionResultType,
    CompetitionType,
)
from results.tests.factories.categories import SportFactory
from results.tests.factories.events import EventFactory
from results.tests.factories.organizations import OrganizationFactory


class CompetitionLevelFactory(DjangoModelFactory[CompetitionLevel]):
    class Meta:
        model = CompetitionLevel
        django_get_or_create = ("abbreviation",)

    name = Faker("company")
    abbreviation = Faker("company_suffix")


class CompetitionTypeFactory(DjangoModelFactory[CompetitionType]):
    class Meta:
        model = CompetitionType
        django_get_or_create = ("abbreviation",)

    name = Faker("currency_name")
    abbreviation = Faker("currency_code")
    sport = SubFactory(SportFactory)
    layout = 1
    number_of_rounds = 2
    max_result = Decimal("1000.000")
    min_result = Decimal("0.000")
    personal = True


class CompetitionLayoutFactory(DjangoModelFactory[CompetitionLayout]):
    class Meta:
        model = CompetitionLayout
        django_get_or_create = ("order", "row")

    type = 1
    label = "S1"
    name = "elim"
    block = 1
    row = 1
    col = 1
    order = 1
    hide = "md"
    show = ""


class CompetitionResultTypeFactory(DjangoModelFactory[CompetitionResultType]):
    class Meta:
        model = CompetitionResultType
        django_get_or_create = ("abbreviation",)

    competition_type = SubFactory(CompetitionTypeFactory)
    name = "Elimination"
    abbreviation = "elim"
    max_result = Decimal("500.000")
    min_result = Decimal("0.000")


class CompetitionFactory(DjangoModelFactory[Competition]):
    class Meta:
        model = Competition

    name = Faker("street_name", locale=settings.FAKER_LOCALE)
    date_start = datetime.date.today()
    date_end = datetime.date.today() + datetime.timedelta(days=1)
    location = Faker("city", locale=settings.FAKER_LOCALE)
    organization = SubFactory(OrganizationFactory)
    type = SubFactory(CompetitionTypeFactory)
    level = SubFactory(CompetitionLevelFactory)
    event = SubFactory(EventFactory)
    layout = 1
    locked = True
    public = True
