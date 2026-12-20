from django.urls import path
from rest_framework import routers

from apps.divari.views import (
    CalculateSeason,
    CalculateSeasonWithoutTrailingSlash,
    CompetitionViewSet,
    ResultViewSet,
    SeasonResultViewSet,
    SeasonViewSet,
    TeamViewSet,
)

router = routers.DefaultRouter()
router.register(r"competitions", CompetitionViewSet)
router.register(r"results", ResultViewSet)
router.register(r"seasons", SeasonViewSet)
router.register(r"seasonresults", SeasonResultViewSet)
router.register(r"teams", TeamViewSet)

urlpatterns = [
    path("calculate/", CalculateSeason.as_view(), name="divari-calculate"),
    path("calculate", CalculateSeasonWithoutTrailingSlash.as_view()),
    *router.urls,
]
