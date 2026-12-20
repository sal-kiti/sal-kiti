"""Make the request user available to the change log, which has no access to the request."""

from collections.abc import Callable
from threading import local

from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import AnonymousUser
from django.http import HttpRequest, HttpResponse

_local = local()


def get_current_user() -> AbstractBaseUser | AnonymousUser | None:
    """Return the user of the request being handled in this thread, or ``None`` outside a request."""
    request: HttpRequest | None = getattr(_local, "request", None)
    if request is None:
        return None
    # Read the user only now: DRF authenticates (e.g. by token) inside the view and then sets request.user.
    return getattr(request, "user", None)


class CurrentUserMiddleware:
    """Store the request for the duration of the request, for the change log."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        """Store the next handler."""
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        """Handle the request with the request stored, and clear it afterwards so it can't leak to later work."""
        _local.request = request
        try:
            return self.get_response(request)
        finally:
            _local.request = None
