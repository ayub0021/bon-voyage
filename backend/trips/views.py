from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from routing.services import RoutingError
from trips.models import TripAnalysis
from trips.serializers import (
    TripAnalysisDetailSerializer,
    TripAnalysisListSerializer,
    TripAnalyzeRequestSerializer,
)
from trips.services import analyze_trip
from weather.services import WeatherServiceError


@api_view(["GET"])
def health_check(request):
    return Response(
        {
            "status": "ok",
            "service": "bon-voyage-api",
            "openrouteservice_configured": bool(settings.OPENROUTESERVICE_API_KEY),
            "weather_provider": "open-meteo",
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
def analyze_trip_view(request):
    serializer = TripAnalyzeRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {
                "error": {
                    "code": "validation_error",
                    "message": "Invalid trip parameters provided.",
                    "details": serializer.errors,
                }
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data
    try:
        result = analyze_trip(
            origin=data["origin"],
            destination=data["destination"],
            departure_date=data["departure_date"].isoformat(),
            departure_time=data["departure_time"].strftime("%H:%M:%S"),
            truck_weight_lbs=float(data["truck_weight_lbs"]),
            checkpoint_interval_miles=int(data["checkpoint_interval_miles"]),
        )
    except RoutingError as exc:
        return Response(
            {
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                }
            },
            status=exc.status_code,
        )
    except WeatherServiceError as exc:
        return Response(
            {
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                }
            },
            status=exc.status_code,
        )

    rec = result["recommendation"]
    trip_record = TripAnalysis.objects.create(
        origin=data["origin"],
        destination=data["destination"],
        origin_resolved=result["trip"]["origin_resolved"],
        destination_resolved=result["trip"]["destination_resolved"],
        departure_date=data["departure_date"],
        departure_time=data["departure_time"],
        truck_weight_lbs=float(data["truck_weight_lbs"]),
        checkpoint_interval_miles=int(data["checkpoint_interval_miles"]),
        recommended_route_id=rec["recommended_route_id"],
        no_safe_route=rec["no_safe_route"],
        recommendation_explanation=rec["explanation"],
        routing_notice=result["routing_notice"],
        analysis_payload=result,
    )

    result["id"] = trip_record.id
    result["created_at"] = trip_record.created_at.isoformat()
    return Response(result, status=status.HTTP_201_CREATED)


@api_view(["GET"])
def list_trips_view(request):
    trips = TripAnalysis.objects.all()[:50]
    serializer = TripAnalysisListSerializer(trips, many=True)
    return Response({"trips": serializer.data}, status=status.HTTP_200_OK)


@api_view(["GET"])
def trip_detail_view(request, trip_id: int):
    trip = get_object_or_404(TripAnalysis, pk=trip_id)
    offset_param = request.query_params.get("offset_hours")
    payload = dict(trip.analysis_payload or {})

    if offset_param is not None:
        try:
            offset = int(offset_param)
        except ValueError:
            return Response(
                {
                    "error": {
                        "code": "invalid_offset",
                        "message": "offset_hours must be an integer between 0 and 48.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        simulations = payload.get("hourly_simulations") or {}
        sim_key = str(offset)
        if sim_key not in simulations:
            return Response(
                {
                    "error": {
                        "code": "offset_out_of_range",
                        "message": "offset_hours must be between 0 and 48.",
                    }
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        sim = simulations[sim_key]
        payload["active_offset_hours"] = offset
        payload["recommendation"] = sim["recommendation"]
        for route in payload.get("routes", []):
            rid = route["route_id"]
            if rid in sim["routes"]:
                route["summary"] = sim["routes"][rid]["summary"]
                route["checkpoints"] = sim["routes"][rid]["checkpoints"]

    serializer = TripAnalysisDetailSerializer(trip)
    response_data = serializer.data
    response_data["analysis_payload"] = payload
    return Response(response_data, status=status.HTTP_200_OK)
