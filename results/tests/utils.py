"""Base test case for the API viewsets."""

from typing import Any, Generic, TypeVar

from django.contrib.auth.models import User
from django.db.models import Model
from django.test import TestCase
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.viewsets import ViewSetMixin

_ModelT = TypeVar("_ModelT", bound=Model)
_T = TypeVar("_T")

# Any: request data holds values of each field's type.
RequestData = dict[str, Any]


def require(value: _T | None) -> _T:
    """Return the value, or fail the test if it is None.

    For nullable fields and relations that the test factories always set.
    """
    if value is None:
        raise AssertionError("Expected a value, got None.")
    return value


class ResultsTestCase(TestCase, Generic[_ModelT]):
    """Call a viewset's actions as a given user.

    Subclasses set ``object``, ``url`` and ``viewset`` in ``setUp()``.
    """

    object: _ModelT
    viewset: type[ViewSetMixin]

    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.url = ""

    def _test_access(self, user: User | None) -> Response:
        request = self.factory.get(self.url + "1/")
        force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"get": "retrieve"})
        return view(request, pk=self.object.pk)

    def _test_list(self, user: User | None) -> Response:
        request = self.factory.get(self.url)
        force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"get": "list"})
        return view(request)

    def _test_create(self, user: User | None, data: RequestData) -> Response:
        request = self.factory.post(self.url, data)
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"post": "create"})
        return view(request)

    def _test_delete(self, user: User | None) -> Response:
        request = self.factory.delete(self.url + "1/")
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"delete": "destroy"})
        return view(request, pk=1)

    def _test_update(self, user: User | None, data: RequestData) -> Response:
        request = self.factory.put(self.url + "1/", data)
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"put": "update"})
        return view(request, pk=1)

    def _test_patch(self, user: User | None, data: RequestData) -> Response:
        request = self.factory.patch(self.url + "1/", data)
        if user:
            force_authenticate(request, user=user)
        view = self.viewset.as_view(actions={"patch": "partial_update"})
        return view(request, pk=1)
