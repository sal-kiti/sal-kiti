"""Check competition type and level requirements, such as a licence, for athletes."""

from collections.abc import Iterable

from results.models.athletes import Athlete
from results.models.competitions import Competition


def get_missing_requirement(competition: Competition, athletes: Iterable[Athlete]) -> str | None:
    """Return the first requirement that an athlete doesn't meet on the competition's start date, or ``None``.

    Requirements are comma-separated athlete information types in the competition type and level. Athletes of
    external organizations are exempt; athletes without an organization are not.
    """
    requirements = competition.type.requirements.split(",") + competition.level.requirements.split(",")
    for requirement in (requirement.strip() for requirement in requirements):
        if not requirement:
            continue
        for athlete in athletes:
            if athlete.organization is not None and athlete.organization.external:
                continue
            if not athlete.info.filter(
                type=requirement, date_start__lte=competition.date_start, date_end__gte=competition.date_start
            ).exists():
                return requirement
    return None
