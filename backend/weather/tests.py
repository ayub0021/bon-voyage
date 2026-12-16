import unittest
from datetime import datetime, timezone

from weather.services import (
    HourlyPoint,
    match_forecast_at_time,
    parse_openmeteo_hourly_payload,
)


class WeatherServiceTests(unittest.TestCase):
    def test_closest_timestamp_matching(self):
        series = [
            HourlyPoint(datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc), 12.0, 0.0, 0.0),
            HourlyPoint(datetime(2026, 12, 16, 11, 0, tzinfo=timezone.utc), 28.5, 0.15, 0.0),
            HourlyPoint(datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc), 18.0, 0.0, 0.0),
        ]
        # Arrival at 10:42 -> closest to 11:00
        snap = match_forecast_at_time(
            series, datetime(2026, 12, 16, 10, 42, tzinfo=timezone.utc)
        )
        self.assertTrue(snap.available)
        self.assertEqual(snap.forecast_timestamp, datetime(2026, 12, 16, 11, 0, tzinfo=timezone.utc))
        self.assertEqual(snap.wind_speed_mph, 28.5)
        self.assertEqual(snap.rainfall_in_hr, 0.15)

    def test_out_of_range_returns_unavailable(self):
        series = [
            HourlyPoint(datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc), 10.0, 0.0, 0.0),
            HourlyPoint(datetime(2026, 12, 16, 11, 0, tzinfo=timezone.utc), 12.0, 0.0, 0.0),
        ]
        snap = match_forecast_at_time(
            series, datetime(2026, 12, 18, 10, 0, tzinfo=timezone.utc)
        )
        self.assertFalse(snap.available)
        self.assertIsNone(snap.wind_speed_mph)

    def test_cm_snowfall_unit_converted_to_inches(self):
        payload = {
            "hourly_units": {"wind_speed_10m": "mp/h", "rain": "inch", "snowfall": "cm"},
            "hourly": {
                "time": ["2026-12-16T10:00"],
                "wind_speed_10m": [20.0],
                "rain": [0.0],
                "snowfall": [2.54],
            },
        }
        pts = parse_openmeteo_hourly_payload(payload)
        self.assertEqual(len(pts), 1)
        self.assertAlmostEqual(pts[0].snowfall_in_hr, 1.0, places=4)
