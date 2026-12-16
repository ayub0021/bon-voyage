"""Checkpoint generation and non-constant-speed ETA calculations along a route."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any


EARTH_RADIUS_MILES = 3958.7613
METERS_TO_MILES = 0.000621371192237334
VALID_CHECKPOINT_INTERVALS = (10, 25, 50)


@dataclass
class RouteVertexProfile:
    lat: float
    lon: float
    cumulative_miles: float
    cumulative_seconds: float


@dataclass
class CheckpointPoint:
    index: int
    lat: float
    lon: float
    distance_from_origin_miles: float
    segment_miles: float
    eta_seconds_from_departure: float
    estimated_arrival_time: datetime
    is_origin: bool = False
    is_destination: bool = False

    def to_base_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "lat": round(self.lat, 6),
            "lon": round(self.lon, 6),
            "distance_from_origin_miles": round(self.distance_from_origin_miles, 2),
            "segment_miles": round(self.segment_miles, 2),
            "eta_seconds_from_departure": round(self.eta_seconds_from_departure, 1),
            "estimated_arrival_time": self.estimated_arrival_time.isoformat(),
            "is_origin": self.is_origin,
            "is_destination": self.is_destination,
        }


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in statute miles between two WGS84 coordinates."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return EARTH_RADIUS_MILES * c


def build_vertex_profile(
    coordinates: list[list[float]],
    total_distance_meters: float,
    total_duration_seconds: float,
    steps: list[dict[str, Any]] | None = None,
) -> list[RouteVertexProfile]:
    """
    Build a cumulative distance (miles) and cumulative duration (seconds) profile
    across every coordinate vertex.

    Uses OpenRouteService per-step durations and way_points when available so slow
    urban/mountain segments and fast highway segments preserve their realistic speeds
    instead of assuming constant speed across the entire trip.
    """
    if len(coordinates) < 2:
        raise ValueError("Route must contain at least two coordinate vertices.")

    n = len(coordinates)
    edge_miles: list[float] = []
    cum_haversine: list[float] = [0.0]

    for i in range(1, n):
        lon1, lat1 = coordinates[i - 1][0], coordinates[i - 1][1]
        lon2, lat2 = coordinates[i][0], coordinates[i][1]
        d = haversine_miles(lat1, lon1, lat2, lon2)
        edge_miles.append(d)
        cum_haversine.append(cum_haversine[-1] + d)

    total_haversine = cum_haversine[-1]
    target_total_miles = (
        total_distance_meters * METERS_TO_MILES
        if total_distance_meters and total_distance_meters > 0
        else total_haversine
    )
    dist_scale = (target_total_miles / total_haversine) if total_haversine > 0 else 1.0
    scaled_edges = [e * dist_scale for e in edge_miles]

    cum_miles = [0.0]
    for e in scaled_edges:
        cum_miles.append(cum_miles[-1] + e)

    # Calculate per-edge durations using ORS step way_points when valid
    edge_durations = [0.0] * (n - 1)
    used_step_timing = False

    if steps:
        covered_edges = [False] * (n - 1)
        for step in steps:
            wp = step.get("way_points") or []
            step_duration = float(step.get("duration", 0.0))
            if len(wp) == 2:
                start_idx, end_idx = int(wp[0]), int(wp[1])
                start_idx = max(0, min(start_idx, n - 1))
                end_idx = max(0, min(end_idx, n - 1))
                if end_idx > start_idx:
                    span_dist = sum(scaled_edges[start_idx:end_idx])
                    span_count = end_idx - start_idx
                    for idx in range(start_idx, end_idx):
                        if span_dist > 0:
                            edge_durations[idx] = step_duration * (scaled_edges[idx] / span_dist)
                        else:
                            edge_durations[idx] = step_duration / span_count
                        covered_edges[idx] = True
                    used_step_timing = True

        # Handle any uncovered edge proportionally if step coverage was partial
        if used_step_timing and not all(covered_edges):
            covered_dur = sum(d for d, cov in zip(edge_durations, covered_edges) if cov)
            remaining_dur = max(0.0, total_duration_seconds - covered_dur)
            uncovered_dist = sum(
                scaled_edges[i] for i, cov in enumerate(covered_edges) if not cov
            )
            uncovered_count = sum(1 for cov in covered_edges if not cov)
            for i, cov in enumerate(covered_edges):
                if not cov:
                    if uncovered_dist > 0:
                        edge_durations[i] = remaining_dur * (scaled_edges[i] / uncovered_dist)
                    else:
                        edge_durations[i] = remaining_dur / max(1, uncovered_count)

    if not used_step_timing:
        for i in range(n - 1):
            if target_total_miles > 0:
                edge_durations[i] = total_duration_seconds * (scaled_edges[i] / target_total_miles)
            else:
                edge_durations[i] = total_duration_seconds / max(1, n - 1)
    else:
        # Normalize step sum slightly if rounding drifted from route summary duration
        step_sum = sum(edge_durations)
        if step_sum > 0 and total_duration_seconds > 0:
            dur_scale = total_duration_seconds / step_sum
            edge_durations = [d * dur_scale for d in edge_durations]

    cum_seconds = [0.0]
    for d in edge_durations:
        cum_seconds.append(cum_seconds[-1] + d)

    return [
        RouteVertexProfile(
            lat=float(coordinates[i][1]),
            lon=float(coordinates[i][0]),
            cumulative_miles=cum_miles[i],
            cumulative_seconds=cum_seconds[i],
        )
        for i in range(n)
    ]


def _interpolate_at_distance(
    profile: list[RouteVertexProfile],
    target_mile: float,
) -> tuple[float, float, float]:
    """Return (lat, lon, eta_seconds) interpolated at `target_mile` along vertex profile."""
    if target_mile <= 0.0:
        return profile[0].lat, profile[0].lon, 0.0

    total_miles = profile[-1].cumulative_miles
    if target_mile >= total_miles:
        return profile[-1].lat, profile[-1].lon, profile[-1].cumulative_seconds

    # Binary search for vertex bracket
    lo, hi = 0, len(profile) - 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if profile[mid].cumulative_miles <= target_mile:
            lo = mid
        else:
            hi = mid

    v1 = profile[lo]
    v2 = profile[hi]
    span = v2.cumulative_miles - v1.cumulative_miles
    ratio = ((target_mile - v1.cumulative_miles) / span) if span > 0 else 0.0
    ratio = max(0.0, min(1.0, ratio))

    lat = v1.lat + (v2.lat - v1.lat) * ratio
    lon = v1.lon + (v2.lon - v1.lon) * ratio
    eta_sec = v1.cumulative_seconds + (v2.cumulative_seconds - v1.cumulative_seconds) * ratio
    return lat, lon, eta_sec


def generate_route_checkpoints(
    coordinates: list[list[float]],
    total_distance_meters: float,
    total_duration_seconds: float,
    departure_dt: datetime,
    interval_miles: int,
    steps: list[dict[str, Any]] | None = None,
) -> list[CheckpointPoint]:
    """
    Generate checkpoints every `interval_miles` (10, 25, or 50 miles) along a route,
    including origin (0 mi) and destination (total miles), with Voronoi distance-weighted
    `segment_miles` summing exactly to total route distance.
    """
    if interval_miles not in VALID_CHECKPOINT_INTERVALS:
        raise ValueError(
            f"Unsupported checkpoint interval {interval_miles}. Must be one of {VALID_CHECKPOINT_INTERVALS}."
        )

    if departure_dt.tzinfo is None:
        departure_dt = departure_dt.replace(tzinfo=timezone.utc)
    else:
        departure_dt = departure_dt.astimezone(timezone.utc)

    profile = build_vertex_profile(
        coordinates=coordinates,
        total_distance_meters=total_distance_meters,
        total_duration_seconds=total_duration_seconds,
        steps=steps,
    )

    total_miles = profile[-1].cumulative_miles
    sample_distances: list[float] = [0.0]

    current = float(interval_miles)
    while current < total_miles - 0.25:
        sample_distances.append(current)
        current += float(interval_miles)

    if total_miles > 0.0:
        sample_distances.append(total_miles)

    # Compute Voronoi midpoint-bounded segment weights so sum(segment_miles) == total_miles
    checkpoints: list[CheckpointPoint] = []
    count = len(sample_distances)
    for idx, dist in enumerate(sample_distances):
        seg_start = 0.0 if idx == 0 else (sample_distances[idx - 1] + dist) / 2.0
        seg_end = total_miles if idx == count - 1 else (dist + sample_distances[idx + 1]) / 2.0
        segment_miles = max(0.0, seg_end - seg_start)

        lat, lon, eta_seconds = _interpolate_at_distance(profile, dist)
        eta_dt = departure_dt + timedelta(seconds=eta_seconds)

        checkpoints.append(
            CheckpointPoint(
                index=idx,
                lat=lat,
                lon=lon,
                distance_from_origin_miles=dist,
                segment_miles=segment_miles,
                eta_seconds_from_departure=eta_seconds,
                estimated_arrival_time=eta_dt,
                is_origin=(idx == 0),
                is_destination=(idx == count - 1),
            )
        )

    return checkpoints
