"""Cached lookups for permission checks."""

from django.contrib.auth.models import Group, User
from django.core.cache import cache
from django.db.models import QuerySet


def get_user_groups(user_id: int) -> QuerySet[Group]:
    """Return the user's groups, cached for 15 seconds.

    Use this to report permissions to the frontend. Check access from the actual groups when modifying information.
    """
    cache_key = f"user_groups_{user_id}"
    cached_groups: QuerySet[Group] | None = cache.get(cache_key)
    if cached_groups is None:
        groups = User.objects.get(pk=user_id).groups.all()
        cache.set(cache_key, groups, 15)
        return groups
    return cached_groups
