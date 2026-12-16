"""Open-Meteo weather forecast integration and timestamp matching."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None


DEFAULT_OPENMETEO_URL = "https://api.open-meteo.com/v1/forecast"
CM_TO_INCHES = 1.0 / 2.54
BATCH_SIZE = 40


class WeatherServiceError(Exception):
    def __init__(self, message: str, status_code: int = 502, code: str = "weather_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


@dataclass
class HourlyPoint:
    timestamp: datetime
    wind_speed_mph: float | None
    rainfall_in_hr: float | None
    snowfall_in_hr: float | None
    temperature_f: float | None = None
    weather_code: int | None = None


@dataclass
class ForecastSnapshot:
    available: bool
    forecast_timestamp: datetime | None = None
    wind_speed_mph: float | None = None
    rainfall_in_hr: float | None = None
    snowfall_in_hr: float | None = None
    temperature_f: float | None = None
    weather_code: int | None = None
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "available": self.available,
            "forecast_timestamp": (
                self.forecast_timestamp.isoformat() if self.forecast_timestamp else None
            ),
            "wind_speed_mph": (
                round(self.wind_speed_mph, 2) if self.wind_speed_mph is not None else None
            ),
            "rainfall_in_hr": (
                round(self.rainfall_in_hr, 3) if self.rainfall_in_hr is not None else None
            ),
            "snowfall_in_hr": (
                round(self.snowfall_in_hr, 3) if self.snowfall_in_hr is not None else None
            ),
            "temperature_f": (
                round(self.temperature_f, 1) if self.temperature_f is not None else None
            ),
            "weather_code": self.weather_code,
            "reason": self.reason,
        }


def _get_openmeteo_url() -> str:
    url = os.environ.get("OPENMETEO_BASE_URL", DEFAULT_OPENMETEO_URL).strip()
    try:
        from django.conf import settings

        if getattr(settings, "configured", False):
            url = getattr(settings, "OPENMETEO_BASE_URL", url) or url
    except ImportError:
        pass
    return url


def _http_get_json(url: str, params: dict[str, Any], timeout: int = 20) -> Any:
    if requests is not None:
        try:
            resp = requests.get(url, params=params, timeout=timeout)
        except requests.RequestException as exc:
            raise WeatherServiceError(
                f"Failed to contact Open-Meteo weather API: {exc}",
                status_code=502,
                code="openmeteo_unreachable",
            ) from exc
        if resp.status_code >= 400:
            raise WeatherServiceError(
                f"Open-Meteo returned HTTP {resp.status_code}: {resp.text[:300]}",
                status_code=502,
                code="openmeteo_http_error",
            )
        return resp.json()

    full_url = f"{url}?{urlencode(params)}"
    req = Request(full_url, method="GET")
    try:
        with urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise WeatherServiceError(
            f"Open-Meteo returned HTTP {exc.code}: {body[:300]}",
            status_code=502,
            code="openmeteo_http_error",
        ) from exc
    except URLError as exc:
        raise WeatherServiceError(
            f"Failed to contact Open-Meteo weather API: {exc.reason}",
            status_code=502,
            code="openmeteo_unreachable",
        ) from exc


def parse_openmeteo_hourly_payload(payload: dict[str, Any]) -> list[HourlyPoint]:
    """Parse one Open-Meteo location payload into normalized HourlyPoint entries (mph & in/hr)."""
    hourly = payload.get("hourly") or {}
    units = payload.get("hourly_units") or {}
    times = hourly.get("time") or []
    winds = hourly.get("wind_speed_10m") or []
    rains = hourly.get("rain") or []
    snows = hourly.get("snowfall") or []
    temps = hourly.get("temperature_2m") or []
    codes = hourly.get("weather_code") or []

    snow_unit = str(units.get("snowfall", "inch")).lower()
    rain_unit = str(units.get("rain", "inch")).lower()

    points: list[HourlyPoint] = []
    for idx, raw_time in enumerate(times):
        try:
            dt = datetime.fromisoformat(str(raw_time))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            else:
                dt = dt.astimezone(timezone.utc)
        except ValueError:
            continue

        wind_val = winds[idx] if idx < len(winds) else None
        rain_val = rains[idx] if idx < len(rains) else None
        snow_val = snows[idx] if idx < len(snows) else None
        temp_val = temps[idx] if idx < len(temps) else None
        code_val = codes[idx] if idx < len(codes) else None

        wind_mph = float(wind_val) if wind_val is not None else None
        rain_in = float(rain_val) if rain_val is not None else None
        snow_in = float(snow_val) if snow_val is not None else None

        if rain_in is not None and rain_unit == "mm":
            rain_in = rain_in / 25.4
        if snow_in is not None and snow_unit == "cm":
            snow_in = snow_in * CM_TO_INCHES

        points.append(
            HourlyPoint(
                timestamp=dt,
                wind_speed_mph=wind_mph,
                rainfall_in_hr=rain_in,
                snowfall_in_hr=snow_in,
                temperature_f=float(temp_val) if temp_val is not None else None,
                weather_code=int(code_val) if code_val is not None else None,
            )
        )
    return points


def fetch_hourly_forecasts_for_coordinates(
    coordinates: list[tuple[float, float]],
    forecast_days: int = 16,
    base_url: str | None = None,
) -> list[list[HourlyPoint]]:
    """
    Fetch Open-Meteo hourly forecasts for a list of (lat, lon) points.
    Batches requests to stay well within URL length limits.
    """
    if not coordinates:
        return []

    url = (base_url or _get_openmeteo_url()).strip()
    all_series: list[list[HourlyPoint]] = []

    for start in range(0, len(coordinates), BATCH_SIZE):
        chunk = coordinates[start : start + BATCH_SIZE]
        lats = ",".join(f"{lat:.5f}" for lat, _ in chunk)
        lons = ",".join(f"{lon:.5f}" for _, lon in chunk)

        data = _http_get_json(
            url,
            params={
                "latitude": lats,
                "longitude": lons,
                "hourly": "wind_speed_10m,rain,snowfall,temperature_2m,weather_code",
                "wind_speed_unit": "mph",
                "precipitation_unit": "inch",
                "temperature_unit": "fahrenheit",
                "timezone": "UTC",
                "forecast_days": max(1, min(16, int(forecast_days))),
            },
        )

        if isinstance(data, list):
            for loc_payload in data:
                all_series.append(parse_openmeteo_hourly_payload(loc_payload))
        elif isinstance(data, dict):
            all_series.append(parse_openmeteo_hourly_payload(data))
        else:
            raise WeatherServiceError(
                "Unexpected response structure from Open-Meteo API.",
                status_code=502,
                code="openmeteo_bad_payload",
            )

    return all_series


def match_forecast_at_time(
    hourly_series: list[HourlyPoint],
    target_dt: datetime,
    max_tolerance_seconds: int = 3600,
) -> ForecastSnapshot:
    """
    Select the closest valid hourly forecast timestamp to `target_dt`.
    If `target_dt` falls outside the available forecast window or lacks required
    weather measurements, return ForecastSnapshot(available=False) without inventing data.
    """
    if target_dt.tzinfo is None:
        target_dt = target_dt.replace(tzinfo=timezone.utc)
    else:
        target_dt = target_dt.astimezone(timezone.utc)

    if not hourly_series:
        return ForecastSnapshot(
            available=False,
            reason="No hourly forecast data returned for this coordinate.",
        )

    valid_points = [
        p
        for p in hourly_series
        if (
            p.wind_speed_mph is not None
            and p.rainfall_in_hr is not None
            and p.snowfall_in_hr is not None
        )
    ]

    if not valid_points:
        return ForecastSnapshot(
            available=False,
            reason="Forecast series contains no valid wind/precipitation measurements.",
        )

    min_ts = valid_points[0].timestamp - timedelta(minutes=30)
    max_ts = valid_points[-1].timestamp + timedelta(minutes=30)

    if target_dt < min_ts or target_dt > max_ts:
        return ForecastSnapshot(
            available=False,
            reason=(
                f"Arrival time {target_dt.isoformat()} falls outside available Open-Meteo "
                f"forecast window ({valid_points[0].timestamp.isoformat()} to {valid_points[-1].timestamp.isoformat()})."
            ),
        )

    closest = min(
        valid_points,
        key=lambda p: abs((p.timestamp - target_dt).total_seconds()),
    )
    delta_sec = abs((closest.timestamp - target_dt).total_seconds())
    if delta_sec > max_tolerance_seconds:
        return ForecastSnapshot(
            available=False,
            reason="No valid hourly forecast slot within 60 minutes of arrival time.",
        )

    return ForecastSnapshot(
        available=True,
        forecast_timestamp=closest.timestamp,
        wind_speed_mph=closest.wind_speed_mph,
        rainfall_in_hr=closest.rainfall_in_hr,
        snowfall_in_hr=closest.snowfall_in_hr,
        temperature_f=closest.temperature_f,
        weather_code=closest.weather_code,
    )
