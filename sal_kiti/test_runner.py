"""Test runner that skips the tests of optional apps that are not installed."""

from collections.abc import Sequence
from typing import Any

from django.conf import settings
from django.test.runner import DiscoverRunner


class KitiTestRunner(DiscoverRunner):
    """Discover core tests and the tests of installed optional apps only.

    Importing an uninstalled app's models fails, so its tests can't be discovered with the default ``"."`` label.
    """

    def build_suite(self, test_labels: Sequence[str] | None = None, **kwargs: Any) -> Any:
        """Build the suite, defaulting to core packages and installed optional apps."""
        if not test_labels:
            test_labels = ["results", "sal_kiti", *settings.KITI_OPTIONAL_APPS]
        return super().build_suite(test_labels, **kwargs)
