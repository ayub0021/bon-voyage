"""End-to-end trip analysis orchestration connecting routing, checkpoints, weather, risk, and recommendations."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from checkpoints.services import CheckpointPoint, generate_route_checkpoints
from recommendations.services import (
    RouteRiskSummary,
    recommend_best_route,
    summarize_route_risk,
)
from risk_engine.engine import evaluate_checkpoint_risk
from routing.services import (
    GeocodedPoint,
    RawRoute,
    fetch_alternative_routes,
    geocode_location,
)
from weather.services import (
    HourlyPoint,
    fetch_hourly_forecasts_for_coordinates,
    match_forecast_at_time,
)


def _evaluate_routes_at_offset(
    route_records: list[tuple[RawRoute, list[CheckpointPoint], list[list[HourlyPoint]]]],
    truck_weight_lbs: float,
    offset_hours: int,
) -> dict[str, Any]:
    """
    Evaluate every checkpoint, route summary, and recommendation at departure + `offset_hours`.
    Used for both baseline (offset=0) and the interactive 0-48h forecast slider.
    """
    summaries: list[RouteRiskSummary] = []
    routes_snapshot: dict[str, Any] = {}

    for raw_route, base_checkpoints, weather_series_list in route_records:
        evaluated_cps: list[dict[str, Any]] = []
        for cp, hourly_series in zip(base_checkpoints, weather_series_list):
            shifted_eta = cp.estimated_arrival_time + timedelta(hours=offset_hours)
            snapshot = match_forecast_at_time(hourly_series, shifted_eta)
            risk = evaluate_checkpoint_risk(
                wind_speed_mph=snapshot.wind_speed_mph,
                rainfall_in_hr=snapshot.rainfall_in_hr,
                snowfall_in_hr=snapshot.snowfall_in_hr,
                truck_weight_lbs=truck_weight_lbs,
                forecast_available=snapshot.available,
            )

            cp_dict = cp.to_base_dict()
            cp_dict["estimated_arrival_time"] = shifted_eta.isoformat()
            cp_dict["weather"] = snapshot.to_dict()
            cp_dict["risk"] = risk.to_dict()
            evaluated_cps.append(cp_dict)

        summary = summarize_route_risk(
            route_id=raw_route.route_id,
            route_name=raw_route.name,
            total_distance_miles=raw_route.distance_miles,
            estimated_duration_seconds=raw_route.duration_seconds,
            evaluated_checkpoints=evaluated_cps,
        )
        summaries.append(summary)
        routes_snapshot[raw_route.route_id] = {
            "summary": summary.to_dict(),
            "checkpoints": evaluated_cps,
        }

    recommendation = recommend_best_route(summaries)
    return {
        "offset_hours": offset_hours,
        "recommendation": recommendation.to_dict(),
        "routes": routes_snapshot,
    }


def analyze_trip(
    origin: str,
    destination: str,
    departure_date: str,
    departure_time: str,
    truck_weight_lbs: float,
    checkpoint_interval_miles: int,
    max_forecast_offset_hours: int = 48,
) -> dict[str, Any]:
    """
    Execute complete weather-aware routing analysis:
    1. Geocode origin & destination (OpenRouteService)
    2. Fetch up to 3 alternative truck routes (OpenRouteService)
    3. Generate checkpoints with segment-duration-aware ETAs
    4. Fetch Open-Meteo hourly weather forecasts for all checkpoint coordinates
    5. Run risk_engine & recommendation engine at baseline (0h) and offsets 0..48h
    """
    departure_dt = datetime.fromisoformat(f"{departure_date}T{departure_time}")
    if departure_dt.tzinfo is None:
        departure_dt = departure_dt.replace(tzinfo=timezone.utc)
    else:
        departure_dt = departure_dt.astimezone(timezone.utc)

    origin_point: GeocodedPoint = geocode_location(origin)
    destination_point: GeocodedPoint = geocode_location(destination)

    raw_routes, routing_notice = fetch_alternative_routes(origin_point, destination_point)

    # Generate checkpoints for each route
    all_coords: list[tuple[float, float]] = []
    route_checkpoints: list[tuple[RawRoute, list[CheckpointPoint]]] = []
    for raw_route in raw_routes:
        cps = generate_route_checkpoints(
            coordinates=raw_route.coordinates,
            total_distance_meters=raw_route.distance_meters,
            total_duration_seconds=raw_route.duration_seconds,
            departure_dt=departure_dt,
            interval_miles=checkpoint_interval_miles,
            steps=raw_route.steps,
        )
        route_checkpoints.append((raw_route, cps))
        for cp in cps:
            all_coords.append((cp.lat, cp.lon))

    # Fetch weather forecasts in batched Open-Meteo calls
    all_weather_series = fetch_hourly_forecasts_for_coordinates(all_coords, forecast_days=16)

    route_records: list[tuple[RawRoute, list[CheckpointPoint], list[list[HourlyPoint]]]] = []
    cursor = 0
    for raw_route, cps in route_checkpoints:
        count = len(cps)
        series_slice = all_weather_series[cursor : cursor + count]
        cursor += count
        route_records.append((raw_route, cps, series_slice))

    # Pre-compute backend risk & recommendation evaluations for offsets 0..48h
    hourly_simulations: dict[str, Any] = {}
    for offset in range(0, max_forecast_offset_hours + 1):
        hourly_simulations[str(offset)] = _evaluate_routes_at_offset(
            route_records=route_records,
            truck_weight_lbs=truck_weight_lbs,
            offset_hours=offset,
        )

    baseline = hourly_simulations["0"]

    routes_payload: list[dict[str, Any]] = []
    for raw_route, _, _ in route_records:
        base_route_eval = baseline["routes"][raw_route.route_id]
        routes_payload.append(
            {
                "route_id": raw_route.route_id,
                "name": raw_route.name,
                "profile": raw_route.profile,
                "preference": raw_route.preference,
                "distance_miles": round(raw_route.distance_miles, 2),
                "duration_seconds": round(raw_route.duration_seconds, 1),
                "duration_minutes": round(raw_route.duration_seconds / 60.0, 1),
                # GeoJSON [lon, lat] converted to Leaflet [lat, lon]
                "geometry": [[round(c[1], 6), round(c[0], 6)] for c in raw_route.coordinates],
                "summary": base_route_eval["summary"],
                "checkpoints": base_route_eval["checkpoints"],
            }
        )

    return {
        "trip": {
            "origin": origin,
            "destination": destination,
            "origin_resolved": origin_point.to_dict(),
            "destination_resolved": destination_point.to_dict(),
            "departure_date": departure_date,
            "departure_time": departure_time,
            "departure_utc": departure_dt.isoformat(),
            "truck_weight_lbs": truck_weight_lbs,
            "checkpoint_interval_miles": checkpoint_interval_miles,
        },
        "routing_notice": routing_notice,
        "routes": routes_payload,
        "recommendation": baseline["recommendation"],
        "hourly_simulations": hourly_simulations,
    }
