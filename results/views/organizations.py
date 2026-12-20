from typing import Any

from django.db.models import Q, QuerySet
from django.http import HttpRequest, HttpResponseBase
from django.utils.decorators import method_decorator
from django.views.decorators.vary import vary_on_cookie
from django_filters import rest_framework as filters
from dry_rest_permissions.generics import DRYPermissions
from rest_framework import viewsets

from results.mixins.eager_loading import eager_load
from results.models.organizations import Area, Organization
from results.serializers.organizations import AreaSerializer, OrganizationSerializer


class AreaViewSet(viewsets.ModelViewSet[Area]):
    """API endpoint for organizational areas.

    list:
    Returns a list of all the existing areas.

    retrieve:
    Returns the given area.

    create:
    Creates a new area instance.

    update:
    Updates a given area.

    partial_update:
    Updates a given area.

    destroy:
    Removes the given area.
    """

    permission_classes = (DRYPermissions,)
    queryset = Area.objects.all()
    serializer_class = AreaSerializer


class OrganizationFilter(filters.FilterSet):
    """
    Custom filters for a competition.
    """

    external = filters.BooleanFilter(field_name="external")
    historical = filters.BooleanFilter(field_name="historical")

    class Meta:
        model = Organization
        fields = ["abbreviation", "external", "historical"]


class OrganizationViewSet(viewsets.ModelViewSet[Organization]):
    """API endpoint for organizations.

    list:
    Returns a list of all the existing organizations.

    retrieve:
    Returns the given organization.

    create:
    Creates a new organization instance.

    update:
    Updates a given organization.

    partial_update:
    Updates a given organization.

    destroy:
    Removes the given organization.
    """

    permission_classes = (DRYPermissions,)
    queryset = Organization.objects.all()
    serializer_class = OrganizationSerializer
    filter_backends = [filters.DjangoFilterBackend]
    filterset_class = OrganizationFilter

    def get_queryset(self) -> QuerySet[Organization]:
        """
        Optionally restricts returned results to user's managed organizations.
        """
        queryset = super().get_queryset()
        own = self.request.query_params.get("own", None)
        if own:
            user = self.request.user
            if not user.is_superuser and not user.is_staff:
                queryset = queryset.filter(Q(group__in=user.groups.all()) | Q(areas__manager__in=user.groups.all()))
        queryset = eager_load(self.get_serializer_class(), queryset)
        return queryset

    # Any: the URL arguments, passed through to View.dispatch().
    @method_decorator(vary_on_cookie)
    def dispatch(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponseBase:
        return super().dispatch(request, *args, **kwargs)
