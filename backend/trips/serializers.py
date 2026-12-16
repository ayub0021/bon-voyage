from rest_framework import serializers

from checkpoints.services import VALID_CHECKPOINT_INTERVALS
from trips.models import TripAnalysis


class TripAnalyzeRequestSerializer(serializers.Serializer):
    origin = serializers.CharField(min_length=2, max_length=200, trim_whitespace=True)
    destination = serializers.CharField(min_length=2, max_length=200, trim_whitespace=True)
    departure_date = serializers.DateField(input_formats=["%Y-%m-%d"])
    departure_time = serializers.TimeField(input_formats=["%H:%M", "%H:%M:%S"])
    truck_weight_lbs = serializers.FloatField(min_value=1.0, max_value=200000.0)
    checkpoint_interval_miles = serializers.IntegerField()

    def validate_checkpoint_interval_miles(self, value: int) -> int:
        if value not in VALID_CHECKPOINT_INTERVALS:
            raise serializers.ValidationError(
                f"Checkpoint interval must be one of {list(VALID_CHECKPOINT_INTERVALS)} miles."
            )
        return value

    def validate(self, attrs):
        origin = attrs.get("origin", "").strip()
        destination = attrs.get("destination", "").strip()
        if origin.lower() == destination.lower():
            raise serializers.ValidationError(
                {"destination": "Destination must be different from origin."}
            )
        return attrs


class TripAnalysisListSerializer(serializers.ModelSerializer):
    class Meta:
        model = TripAnalysis
        fields = [
            "id",
            "origin",
            "destination",
            "departure_date",
            "departure_time",
            "truck_weight_lbs",
            "checkpoint_interval_miles",
            "recommended_route_id",
            "no_safe_route",
            "recommendation_explanation",
            "created_at",
        ]


class TripAnalysisDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = TripAnalysis
        fields = [
            "id",
            "origin",
            "destination",
            "origin_resolved",
            "destination_resolved",
            "departure_date",
            "departure_time",
            "truck_weight_lbs",
            "checkpoint_interval_miles",
            "recommended_route_id",
            "no_safe_route",
            "recommendation_explanation",
            "routing_notice",
            "analysis_payload",
            "created_at",
        ]
