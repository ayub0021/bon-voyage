"""OpenRouteService integration for geocoding and alternative truck routing."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

try:
    import requests
except ImportError:  # pragma: no cover - fallback when running standalone without requests
    requests = None


METERS_TO_MILES = 0.000621371192237334
DEFAULT_ORS_BASE_URL = "https://api.heigit.org/openrouteservice"


class RoutingError(Exception):
    """Base routing exception with HTTP status code and error code."""

    def __init__(self, message: str, status_code: int = 502, code: str = "routing_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class RoutingConfigurationError(RoutingError):
    def __init__(self, message: str = "OPENROUTESERVICE_API_KEY is not configured on the server."):
        super().__init__(message, status_code=503, code="routing_not_configured")


class GeocodingNotFoundError(RoutingError):
    def __init__(self, place: str):
        super().__init__(
            f"Unable to geocode location: '{place}'. Please provide a more specific city, state, or address.",
            status_code=400,
            code="geocoding_not_found",
        )


@dataclass
class GeocodedPoint:
    query: str
    label: str
    lat: float
    lon: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "label": self.label,
            "lat": round(self.lat, 6),
            "lon": round(self.lon, 6),
        }


@dataclass
class RawRoute:
    route_id: str
    name: str
    profile: str
    preference: str
    distance_meters: float
    duration_seconds: float
    coordinates: list[list[float]]  # [[lon, lat], ...]
    steps: list[dict[str, Any]] = field(default_factory=list)

    @property
    def distance_miles(self) -> float:
        return self.distance_meters * METERS_TO_MILES


def _get_ors_config() -> tuple[str, str]:
    api_key = os.environ.get("OPENROUTESERVICE_API_KEY", "").strip()
    base_url = os.environ.get("OPENROUTESERVICE_BASE_URL", DEFAULT_ORS_BASE_URL).strip().rstrip("/")
    try:
        from django.conf import settings

        if getattr(settings, "configured", False):
            api_key = getattr(settings, "OPENROUTESERVICE_API_KEY", api_key) or api_key
            base_url = getattr(settings, "OPENROUTESERVICE_BASE_URL", base_url) or base_url
    except ImportError:
        pass
    return api_key, base_url


def _http_get_json(url: str, params: dict[str, Any], headers: dict[str, str] | None = None, timeout: int = 15) -> dict[str, Any]:
    if requests is not None:
        resp = requests.get(url, params=params, headers=headers or {}, timeout=timeout)
        if resp.status_code >= 400:
            raise RoutingError(
                f"OpenRouteService geocoding request failed ({resp.status_code}): {resp.text[:300]}",
                status_code=502 if resp.status_code >= 500 else 400,
                code="ors_geocoding_error",
            )
        return resp.json()

    full_url = f"{url}?{urlencode(params)}"
    req = Request(full_url, headers=headers or {}, method="GET")
    try:
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise RoutingError(
            f"OpenRouteService geocoding request failed ({exc.code}): {body[:300]}",
            status_code=502 if exc.code >= 500 else 400,
            code="ors_geocoding_error",
        ) from exc
    except URLError as exc:
        raise RoutingError(
            f"Unable to reach OpenRouteService geocoding service: {exc.reason}",
            status_code=502,
            code="ors_unreachable",
        ) from exc


def _http_post_json(
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str],
    timeout: int = 20,
) -> tuple[int, dict[str, Any]]:
    if requests is not None:
        resp = requests.post(url, json=payload, headers=headers, timeout=timeout)
        try:
            data = resp.json()
        except ValueError:
            data = {"error": {"message": resp.text[:300]}}
        return resp.status_code, data

    req = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={**headers, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        try:
            data = json.loads(body)
        except ValueError:
            data = {"error": {"message": body[:300]}}
        return exc.code, data
    except URLError as exc:
        raise RoutingError(
            f"Unable to reach OpenRouteService directions service: {exc.reason}",
            status_code=502,
            code="ors_unreachable",
        ) from exc


def geocode_location(place: str, api_key: str | None = None, base_url: str | None = None) -> GeocodedPoint:
    """Geocode a place name or address using OpenRouteService Pelias geocoder."""
    cfg_key, cfg_url = _get_ors_config()
    key = (api_key or cfg_key).strip()
    url_root = (base_url or cfg_url).rstrip("/")

    if not key:
        raise RoutingConfigurationError()

    data = _http_get_json(
        "https://api.heigit.org/pelias/v1/search",
        params={"api_key": key, "text": place, "size": 1},
    )
    features = data.get("features") or []
    if not features:
        raise GeocodingNotFoundError(place)

    feature = features[0]
    coords = feature.get("geometry", {}).get("coordinates") or []
    if len(coords) < 2:
        raise GeocodingNotFoundError(place)

    lon, lat = float(coords[0]), float(coords[1])
    label = feature.get("properties", {}).get("label") or place
    return GeocodedPoint(query=place, label=label, lat=lat, lon=lon)


def _geometry_signature(coords: list[list[float]]) -> str:
    """Stable signature for deduplicating identical ORS routes."""
    if not coords:
        return ""
    sample_step = max(1, len(coords) // 25)
    sampled = [
        f"{round(c[0], 4)},{round(c[1], 4)}"
        for c in coords[::sample_step]
    ]
    sampled.append(f"{round(coords[-1][0], 4)},{round(coords[-1][1], 4)}")
    return hashlib.sha1("|".join(sampled).encode("utf-8")).hexdigest()[:12]


def _extract_routes_from_geojson(
    geojson_data: dict[str, Any],
    profile: str,
    preference: str,
    label_prefix: str = "Route",
) -> list[RawRoute]:
    routes: list[RawRoute] = []
    features = geojson_data.get("features") or []
    for idx, feat in enumerate(features):
        geom = feat.get("geometry") or {}
        coords = geom.get("coordinates") or []
        props = feat.get("properties") or {}
        summary = props.get("summary") or {}
        segments = props.get("segments") or []

        steps: list[dict[str, Any]] = []
        for seg in segments:
            for step in seg.get("steps") or []:
                steps.append(
                    {
                        "distance": float(step.get("distance", 0.0)),
                        "duration": float(step.get("duration", 0.0)),
                        "way_points": step.get("way_points") or [],
                        "instruction": step.get("instruction", ""),
                    }
                )

        distance_m = float(summary.get("distance", 0.0))
        duration_s = float(summary.get("duration", 0.0))
        if not coords or distance_m <= 0:
            continue

        routes.append(
            RawRoute(
                route_id=f"route-{len(routes) + 1}",
                name=f"{label_prefix} {idx + 1}",
                profile=profile,
                preference=preference,
                distance_meters=distance_m,
                duration_seconds=duration_s,
                coordinates=[[float(c[0]), float(c[1])] for c in coords],
                steps=steps,
            )
        )
    return routes


def fetch_alternative_routes(
    origin_point: GeocodedPoint,
    destination_point: GeocodedPoint,
    api_key: str | None = None,
    base_url: str | None = None,
) -> tuple[list[RawRoute], str | None]:
    """
    Request up to three alternative driving routes from OpenRouteService.

    1. Tries `driving-hgv` with `alternative_routes` (target_count=3).
    2. If ORS rejects `alternative_routes` (for instance, corridors >100km where ORS
       restricts alternative_routes), queries distinct route preferences
       (`recommended`, `fastest`, `shortest`) and deduplicates by geometry.
    3. Never invents fake routes; returns a clear notice if < 3 alternatives exist.
    """
    cfg_key, cfg_url = _get_ors_config()
    key = (api_key or cfg_key).strip()
    url_root = (base_url or cfg_url).rstrip("/")

    if not key:
        raise RoutingConfigurationError()

    headers = {"Authorization": key, "Accept": "application/json, application/geo+json"}
    coords_payload = [
        [origin_point.lon, origin_point.lat],
        [destination_point.lon, destination_point.lat],
    ]

    collected: list[RawRoute] = []
    seen_sigs: set[str] = set()
    notice_parts: list[str] = []

    def add_unique(candidates: list[RawRoute], label_override: str | None = None) -> None:
        for route in candidates:
            sig = _geometry_signature(route.coordinates)
            if sig and sig not in seen_sigs:
                seen_sigs.add(sig)
                route_idx = len(collected) + 1
                route.route_id = f"route-{route_idx}"
                route.name = label_override or f"Route {chr(64 + route_idx)}"
                collected.append(route)

    # Attempt 1: Native alternative_routes on driving-hgv, then driving-car if HGV fails
    for profile in ("driving-hgv", "driving-car"):
        endpoint = f"{url_root}/v2/directions/{profile}/geojson"
        status, data = _http_post_json(
            endpoint,
            payload={
                "coordinates": coords_payload,
                "instructions": True,
                "preference": "recommended",
                "alternative_routes": {
                    "target_count": 3,
                    "weight_factor": 1.4,
                    "share_factor": 0.6,
                },
            },
            headers=headers,
        )
        if status < 400 and data.get("features"):
            add_unique(_extract_routes_from_geojson(data, profile=profile, preference="alternative"))
            if profile == "driving-car":
                notice_parts.append("Used standard driving profile after HGV profile returned no routes.")
            break

        err_msg = (data.get("error") or {}).get("message", "") if isinstance(data, dict) else ""
        if status in (401, 403):
            raise RoutingError(
                "OpenRouteService rejected the configured API key.",
                status_code=502,
                code="ors_auth_failed",
            )
        if status == 429:
            raise RoutingError(
                "OpenRouteService rate limit exceeded. Please retry shortly.",
                status_code=429,
                code="ors_rate_limited",
            )

        # Fallback for long corridors (>100 km) where ORS forbids `alternative_routes`
        if status == 400:
            if profile == "driving-hgv":
                for pref, pref_label in (
                    ("recommended", "Recommended Corridor"),
                    ("fastest", "Fastest Corridor"),
                    ("shortest", "Shortest Corridor"),
                ):
                    p_status, p_data = _http_post_json(
                        endpoint,
                        payload={
                            "coordinates": coords_payload,
                            "instructions": True,
                            "preference": pref,
                        },
                        headers=headers,
                    )
                    if p_status < 400 and p_data.get("features"):
                        extracted = _extract_routes_from_geojson(
                            p_data, profile=profile, preference=pref
                        )
                        for r in extracted:
                            add_unique([r], label_override=f"Route {chr(65 + len(collected))} ({pref_label})")
                    if len(collected) >= 3:
                        break
            if collected:
                if err_msg:
                    notice_parts.append(
                        f"Queried recommended/fastest/shortest preferences because ORS alternative_routes was unavailable ({err_msg})."
                    )
                break

    if not collected:
        raise RoutingError(
            "OpenRouteService could not generate a drivable truck route between these locations.",
            status_code=400,
            code="no_routes_found",
        )

    if len(collected) < 3:
        notice_parts.append(
            f"OpenRouteService returned {len(collected)} distinct route alternative(s) out of 3 requested for this origin and destination."
        )

    return collected[:3], (" ".join(notice_parts) if notice_parts else None)
