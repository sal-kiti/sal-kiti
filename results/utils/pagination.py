"""Pagination for the frontend's pagination component."""

from collections import OrderedDict
from typing import Any

from rest_framework import pagination
from rest_framework.response import Response


class CustomPagePagination(pagination.PageNumberPagination):
    """Page number pagination that also returns the page number, page size and page count."""

    page_size_query_param = "limit"

    # data is Any, as in the base class: it is whatever the serializer returned.
    def get_paginated_response(self, data: Any) -> Response:
        """Return the page of ``data`` with the pagination fields."""
        # paginate_queryset() sets page and request; before that, they don't exist at all.
        page = getattr(self, "page", None)
        request = getattr(self, "request", None)
        if page is None or request is None:
            raise RuntimeError("Call paginate_queryset() before get_paginated_response().")
        return Response(
            OrderedDict(
                [
                    ("next", self.get_next_link()),
                    ("previous", self.get_previous_link()),
                    ("count", page.paginator.count),
                    ("page", page.number),
                    ("limit", self.get_page_size(request)),
                    ("num_page", page.paginator.num_pages),
                    ("results", data),
                ]
            )
        )
