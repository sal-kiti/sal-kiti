"""Write model changes to Django's admin log."""

import json
from typing import TYPE_CHECKING, Any

from django.conf import settings
from django.contrib.admin.models import ADDITION, CHANGE, DELETION, LogEntry
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.forms.models import model_to_dict

from results.middleware.current_user import get_current_user

# The mixin is always combined with a model; tell mypy so, without changing the runtime class hierarchy.
if TYPE_CHECKING:
    _ModelBase = models.Model
else:
    _ModelBase = object


class LogChangesMixing(_ModelBase):
    """Logging mixing which writes changes to Django's admin log.

    Logs add, delete and modified fields for all models using a mixin
    and values for the fields defined in the LOG_VALUE_FIELDS setting.
    """

    # Any: the same arguments as Model.__init__().
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Remember the initial field values, to log what changes."""
        super().__init__(*args, **kwargs)
        fields = [field.name for field in self._meta.fields]
        initial: dict[str, Any] = {}
        for key in self.__dict__:
            if key in fields:
                initial[key] = self.__dict__[key]
        self.__initial = initial

    @property
    def changed_fields(self) -> list[str]:
        """Return the names of the changed fields."""
        changed_fields = []
        for key in self.diff.keys():
            changed_fields.append(key)
        return changed_fields

    @property
    def diff(self) -> dict[str, tuple[Any, Any]]:
        """Return ``{field: (initial value, current value)}`` for the changed fields."""
        d1 = self.__initial
        d2 = self._dict
        diffs = [(k, (v, d2[k])) for k, v in d1.items() if k in d2 and v != d2[k]]
        return dict(diffs)

    @property
    def _dict(self) -> dict[str, Any]:
        """Return the current field values."""
        return model_to_dict(self, fields=[field.name for field in self._meta.fields])

    # Any: the same arguments as Model.delete().
    def delete(self, *args: Any, **kwargs: Any) -> tuple[int, dict[str, int]]:
        """Delete the object and log the deletion."""
        object_id = self.pk
        user_id = self._log_user_id()
        deleted = super().delete(*args, **kwargs)
        self._log(user_id, object_id, DELETION, "Deleted")
        return deleted

    @staticmethod
    def _log_user_id() -> int:
        """Return the id of the request user, or ``DEFAULT_LOG_USER_ID`` outside a request or for anonymous users."""
        user = get_current_user()
        if user is not None and user.pk:
            return int(user.pk)
        return int(settings.DEFAULT_LOG_USER_ID)

    def _log(self, user_id: int, object_id: Any, action_flag: int, change_message: str) -> None:
        """Write an admin log entry for this object.

        Same as the LogEntryManager.log_action() that Django 6.0 removes. Its replacement, log_actions(), can't log
        a deleted object, whose pk is None by then.
        """
        LogEntry.objects.create(
            user_id=user_id,
            content_type=ContentType.objects.get_for_model(self),
            object_id=str(object_id),
            object_repr=str(self)[:200],
            action_flag=action_flag,
            change_message=change_message,
        )

    def _add_message(self) -> list[str]:
        """Return the values of this model's ``LOG_VALUE_FIELDS`` for the addition message."""
        add_message = []
        if type(self).__name__ in settings.LOG_VALUE_FIELDS:
            for field in settings.LOG_VALUE_FIELDS[type(self).__name__]:
                if field in self._dict:
                    add_message.append(field + ": " + str(self._dict[field]))
        return add_message

    def _change_message(self) -> list[str]:
        """Return the changed fields, with the new value for this model's ``LOG_VALUE_FIELDS``."""
        change_message = []
        for field in self.changed_fields:
            if (
                type(self).__name__ in settings.LOG_VALUE_FIELDS
                and field in settings.LOG_VALUE_FIELDS[type(self).__name__]
            ):
                change_message.append(field + ": " + str(self.diff[field][1]))
            else:
                change_message.append(field)
        return change_message

    # Any: the same arguments as Model.save().
    def save(self, *args: Any, **kwargs: Any) -> None:
        """Save the object and log the addition or the changed fields."""
        action_flag = CHANGE if self.pk else ADDITION
        user_id = self._log_user_id()
        super().save(*args, **kwargs)
        change_message: list[dict[str, Any]] = []
        if action_flag == ADDITION:
            change_message.append({"added": {}})
            change_message.append({"changed": {"fields": self._add_message()}})
        else:
            if self.changed_fields:
                change_message.append({"changed": {"fields": self._change_message()}})
        if change_message:
            self._log(user_id, self.pk, action_flag, json.dumps(change_message))
