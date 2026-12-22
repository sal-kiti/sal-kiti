"""Role checks for permission rules, where a missing relation means that nobody has the role.

Sports, organizations and organization groups are nullable relations (``SET_NULL`` when deleted), so the
permission checks call these helpers instead of the model methods directly.
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.contrib.auth.models import AnonymousUser, User

    from results.models.organizations import Organization
    from results.models.sports import Sport


def is_sport_manager(sport: "Sport | None", user: "User | AnonymousUser") -> bool:
    """Return whether the user manages the sport. Nobody manages a missing sport."""
    return sport is not None and sport.is_manager(user)


def is_organization_manager(organization: "Organization | None", user: "User | AnonymousUser") -> bool:
    """Return whether the user manages the organization directly or through an area."""
    return organization is not None and organization.is_manager(user)


def is_area_manager(organization: "Organization | None", user: "User | AnonymousUser") -> bool:
    """Return whether the user manages an area that the organization belongs to."""
    return organization is not None and organization.is_area_manager(user)


def is_organization_member(organization: "Organization | None", user: "User | AnonymousUser") -> bool:
    """Return whether the user is in the organization's group. An organization without a group has no members."""
    return organization is not None and organization.group is not None and organization.group in user.groups.all()
