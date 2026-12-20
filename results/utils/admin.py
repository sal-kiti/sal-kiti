"""Admin base class that can take the model as a type argument."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.contrib.admin import ModelAdmin as ModelAdmin
else:
    from typing import Any

    from django.contrib import admin

    class _GenericModelAdmin:
        """Return Django's ModelAdmin for ``ModelAdmin[SomeModel]``.

        Only django-stubs make ModelAdmin generic. django_stubs_ext.monkeypatch() would do the same at runtime,
        but django-stubs-ext is a development dependency.
        """

        # Any: the model class used as the type argument.
        def __getitem__(self, model: Any) -> type[admin.ModelAdmin]:
            return admin.ModelAdmin

    ModelAdmin = _GenericModelAdmin()
