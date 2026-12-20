import re
from pathlib import Path
from unittest.mock import patch

from django.apps import apps
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase
from django.urls import NoReverseMatch, reverse

from sal_kiti.settings.optional_apps import (
    AVAILABLE_OPTIONAL_APPS,
    resolve_optional_apps,
)

PROJECT_ROOT = Path(settings.BASE_DIR).parent
AVAILABLE_PATH = "sal_kiti.settings.optional_apps.AVAILABLE_OPTIONAL_APPS"


class ResolveOptionalAppsTestCase(SimpleTestCase):
    def test_defaults_to_no_apps(self) -> None:
        self.assertEqual(resolve_optional_apps([]), [])

    def test_returns_configured_apps_without_duplicates_in_order(self) -> None:
        with patch(AVAILABLE_PATH, ("apps.first", "apps.second")):
            configured = ["apps.second", "apps.first", "apps.second"]
            self.assertEqual(resolve_optional_apps(configured), ["apps.second", "apps.first"])

    def test_unknown_app_raises(self) -> None:
        with patch(AVAILABLE_PATH, ("apps.first",)):
            with self.assertRaisesMessage(ImproperlyConfigured, "apps.unknown"):
                resolve_optional_apps(["apps.first", "apps.unknown"])

    def test_environment_overrides_configured_apps(self) -> None:
        with patch(AVAILABLE_PATH, ("apps.first", "apps.second")):
            self.assertEqual(resolve_optional_apps(["apps.first"], " apps.second , "), ["apps.second"])

    def test_empty_environment_disables_apps(self) -> None:
        with patch(AVAILABLE_PATH, ("apps.first",)):
            self.assertEqual(resolve_optional_apps(["apps.first"], ""), [])

    def test_unknown_app_in_environment_raises(self) -> None:
        with self.assertRaises(ImproperlyConfigured):
            resolve_optional_apps([], "results")

    def test_installed_apps_include_resolved_optional_apps(self) -> None:
        for app in settings.KITI_OPTIONAL_APPS:
            self.assertTrue(apps.is_installed(app))


class CoreIndependenceTestCase(SimpleTestCase):
    """Core code must work without optional apps, so it must never import them."""

    IMPORT_PATTERN = re.compile(r"^\s*(from|import)\s+apps(\.|\s|$)", re.MULTILINE)

    def test_core_does_not_import_optional_apps(self) -> None:
        offenders = [
            str(path.relative_to(PROJECT_ROOT))
            for package in ("results", "sal_kiti")
            for path in (PROJECT_ROOT / package).rglob("*.py")
            if self.IMPORT_PATTERN.search(path.read_text(encoding="utf-8"))
        ]
        self.assertEqual(offenders, [])

    def test_available_apps_exist(self) -> None:
        for app in AVAILABLE_OPTIONAL_APPS:
            self.assertTrue((PROJECT_ROOT / Path(*app.split("."))).is_dir(), app)


class OptionalAppUrlsTestCase(SimpleTestCase):
    def test_urls_mounted_only_for_installed_apps(self) -> None:
        url_names: dict[str, tuple[str, dict[str, object]]] = {
            "apps.sjal_ranking": ("sjal-ranking-v2", {"division": "y"}),
            "apps.divari": ("divari-calculate", {}),
            "apps.pohjolan_malja": ("sal-pohjolan-malja", {"year": 2026}),
        }
        for app, (name, kwargs) in url_names.items():
            with self.subTest(app=app):
                if apps.is_installed(app):
                    self.assertTrue(reverse(name, kwargs=kwargs))
                else:
                    with self.assertRaises(NoReverseMatch):
                        reverse(name, kwargs=kwargs)


class TypeCheckingSettingsTestCase(SimpleTestCase):
    def test_installs_every_optional_app_once(self) -> None:
        from sal_kiti.settings import type_checking

        self.assertEqual(type_checking.KITI_OPTIONAL_APPS, list(AVAILABLE_OPTIONAL_APPS))
        for app in AVAILABLE_OPTIONAL_APPS:
            self.assertEqual(type_checking.INSTALLED_APPS.count(app), 1)
