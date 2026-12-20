"""API exception with a configurable status code and field."""

from typing import TYPE_CHECKING

from rest_framework import status
from rest_framework.exceptions import APIException

if TYPE_CHECKING:
    from django_stubs_ext import StrOrPromise


class CustomValidation(APIException):
    """Return ``{field: [detail]}`` with the given status code, e.g. 403 for a field the user may not change."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_detail = "A server error occurred."

    def __init__(self, detail: "StrOrPromise", field: str | None, status_code: int | None) -> None:
        """Set the error detail for ``field``, or the default detail if ``field`` is ``None``."""
        if status_code is not None:
            self.status_code = status_code
        if field is not None:
            super().__init__({field: detail})
        else:
            super().__init__({"detail": self.default_detail})
