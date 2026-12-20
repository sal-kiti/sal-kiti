from factory import fuzzy
from factory.declarations import SubFactory
from factory.django import DjangoModelFactory

from results.models.results import Result, ResultPartial
from results.tests.factories.athletes import AthleteFactory
from results.tests.factories.categories import CategoryFactory
from results.tests.factories.competitions import (
    CompetitionFactory,
    CompetitionResultTypeFactory,
)
from results.tests.factories.organizations import OrganizationFactory


class ResultFactory(DjangoModelFactory[Result]):
    class Meta:
        model = Result
        django_get_or_create = ("athlete", "competition")

    competition = SubFactory(CompetitionFactory)
    athlete = SubFactory(AthleteFactory)
    organization = SubFactory(OrganizationFactory)
    category = SubFactory(CategoryFactory)
    elimination_category = category
    result = fuzzy.FuzzyDecimal(0.000, 1000.000, 3)
    decimals = 1
    position = fuzzy.FuzzyInteger(1, 100)
    approved = True
    public = True


class ResultPartialFactory(DjangoModelFactory[ResultPartial]):
    class Meta:
        model = ResultPartial
        django_get_or_create = ("result", "type", "order")

    result = SubFactory(ResultFactory)
    type = SubFactory(CompetitionResultTypeFactory)
    order = 1
    value = fuzzy.FuzzyDecimal(0.000, 100.000, 3)
    time = None
