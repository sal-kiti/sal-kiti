from typing import Any

from django.db.models import Count
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.divari.models import Season, Team


@receiver(post_save, sender=Season)
def copy_teams(sender: type[Season], instance: Season, created: bool = False, **kwargs: Any) -> None:
    """Copy teams to a new season from the previous one.

    A team is copied if it has at least as many results as the previous season counted.
    """
    if not created:
        return
    previous_season = Season.objects.filter(date_end__lt=instance.date_start).order_by("-date_end").first()
    if previous_season is None:
        return
    teams = Team.objects.filter(season=previous_season).annotate(team_result_count=Count("teamresult"))
    for team in teams.filter(team_result_count__gte=previous_season.result_count):
        Team.objects.get_or_create(
            season=instance,
            bow_type=team.bow_type,
            organization_id=team.organization_id,
            number=team.number,
            defaults={"division": team.division},
        )
