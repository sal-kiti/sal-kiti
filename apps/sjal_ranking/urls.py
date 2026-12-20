from django.urls import path

from apps.sjal_ranking.views import ranking, ranking_legacy

urlpatterns = [
    path("ranking/<str:division>/", ranking_legacy, name="sjal-ranking"),
    path("ranking/v2/<str:division>/", ranking, name="sjal-ranking-v2"),
]
