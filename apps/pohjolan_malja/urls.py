from django.urls import path

from apps.pohjolan_malja.views import pohjolan_malja

urlpatterns = [
    path("pohjolanmalja/<int:year>/", pohjolan_malja, name="sal-pohjolan-malja"),
]
