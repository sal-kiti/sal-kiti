from rest_framework import serializers

from ..models.categories import Category
from ..models.organizations import Organization
from ..models.results import Result
from .athletes import AthleteSerializer
from .competitions import CompetitionSerializer
from .results import ResultPartialSerializer


class ResultDetailSerializer(serializers.ModelSerializer[Result]):
    """
    Serializer for a detailed information about single result
    """

    athlete = AthleteSerializer(read_only=True)
    competition = CompetitionSerializer(read_only=True)
    # DRF moves declared fields into _declared_fields, so this field doesn't replace BaseSerializer.partial.
    partial = ResultPartialSerializer(many=True, read_only=True)  # type: ignore[assignment]
    category = serializers.SlugRelatedField[Category](read_only=True, slug_field="abbreviation")
    elimination_category = serializers.SlugRelatedField[Category](read_only=True, slug_field="abbreviation")
    organization = serializers.SlugRelatedField[Organization](read_only=True, slug_field="abbreviation")

    class Meta:
        model = Result
        fields = (
            "id",
            "competition",
            "athlete",
            "organization",
            "category",
            "elimination_category",
            "result",
            "result_code",
            "position",
            "approved",
            "info",
            "partial",
        )
