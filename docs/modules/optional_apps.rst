Optional apps
=============
Deployment-specific features are optional apps under ``apps/``. They are enabled with the ``KITI_OPTIONAL_APPS``
setting or environment variable, e.g. ``KITI_OPTIONAL_APPS = ["apps.divari", "apps.sjal_ranking"]``. Core code never
imports them.

SJAL divari
-----------
Divari is a team competition for archery clubs, organized in seasons. Clubs report their archers' results from
divari competitions. Each bow type's results in a competition are split into teams, best results first: three
archers per team, or two for junior bow types from the 2023 season onwards. A team's season result is the sum of its
best ``result_count`` team results.

Organization members may add competitions and results for their organization. Staff manage seasons and teams and
recalculate results, either through the API or with ``python manage.py divaricalculation``. When a season is
created, teams with enough results in the previous season are copied to it.

.. figure:: ../_static/divari.png
   :scale: 50 %
   :alt: divari database structure

   Divari database structure

.. automodule:: apps.divari.models
    :members: Competition, Season, Team, TeamResult, SeasonResult, Result

.. automodule:: apps.divari.utils
    :members:

SAL Pohjolan Malja
------------------
Pohjolan Malja is a club competition scored from SM competition results during a calendar year. In each
competition and category, the best eight athletes or teams earn points for their club: 8 for the first, 7 for the
second and so on. Results from external organizations don't earn points and don't take a points position. Staff
only, at ``/api/sal/pohjolanmalja/<year>/``.

.. automodule:: apps.pohjolan_malja.views
    :members: pohjolan_malja

SJAL ranking
------------
Ranks archers by their best indoor, 70 m and 1440 round results from public competition results of the last two
years.

.. automodule:: apps.sjal_ranking.services
    :members: calculate_ranking, rank_entries, RankingRules

.. automodule:: apps.sjal_ranking.views
    :members: ranking, ranking_legacy
