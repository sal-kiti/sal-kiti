import datetime

from django.conf import settings
from factory.declarations import SubFactory
from factory.django import DjangoModelFactory
from factory.faker import Faker

from results.models.events import Event, EventContact
from results.tests.factories.organizations import OrganizationFactory


class EventFactory(DjangoModelFactory[Event]):
    class Meta:
        model = Event
        django_get_or_create = ("name",)

    name = Faker("street_name", locale=settings.FAKER_LOCALE)
    date_start = datetime.date.today()
    date_end = datetime.date.today() + datetime.timedelta(days=1)
    location = Faker("city", locale=settings.FAKER_LOCALE)
    organization = SubFactory(OrganizationFactory)
    locked = True
    public = True


class EventContactFactory(DjangoModelFactory[EventContact]):
    class Meta:
        model = EventContact
        django_get_or_create = ("event", "type")

    event = SubFactory(EventFactory)
    type = "contact"
    athlete = None
    first_name = Faker("first_name", locale=settings.FAKER_LOCALE)
    last_name = Faker("last_name", locale=settings.FAKER_LOCALE)
    email = Faker("email", locale=settings.FAKER_LOCALE)
    phone = ""
