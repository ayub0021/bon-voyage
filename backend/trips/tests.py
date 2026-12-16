from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient

from routing.services import GeocodedPoint, RawRoute
from weather.services import HourlyPoint


class TripApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_health_endpoint(self):
        resp = self.client.get("/api/health/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["status"], "ok")

    def test_validation_rejects_invalid_interval(self):
        resp = self.client.post(
            "/api/trips/analyze/",
            {
                "origin": "Chicago, IL",
                "destination": "Indianapolis, IN",
                "departure_date": "2026-12-16",
                "departure_time": "08:00",
                "truck_weight_lbs": 42000,
                "checkpoint_interval_miles": 15,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("error", resp.data)

    @patch("trips.services.fetch_hourly_forecasts_for_coordinates")
    @patch("trips.services.fetch_alternative_routes")
    @patch("trips.services.geocode_location")
    def test_analyze_and_retrieve_trip(self, mock_geocode, mock_routes, mock_weather):
        from datetime import datetime, timedelta, timezone

        mock_geocode.side_effect = [
            GeocodedPoint("Chicago, IL", "Chicago, IL, USA", 41.8781, -87.6298),
            GeocodedPoint("Milwaukee, WI", "Milwaukee, WI, USA", 43.0389, -87.9065),
        ]
        mock_routes.return_value = (
            [
                RawRoute(
                    route_id="route-1",
                    name="Route A",
                    profile="driving-hgv",
                    preference="alternative",
                    distance_meters=148000.0,
                    duration_seconds=5700.0,
                    coordinates=[[-87.6298, 41.8781], [-87.8, 42.45], [-87.9065, 43.0389]],
                )
            ],
            "OpenRouteService returned 1 distinct route alternative(s) out of 3 requested for this origin and destination.",
        )

        base_dt = datetime(2026, 12, 16, 8, 0, tzinfo=timezone.utc)
        series = [
            HourlyPoint(base_dt + timedelta(hours=h), 15.0, 0.0, 0.0, 34.0, 1)
            for h in range(72)
        ]
        mock_weather.return_value = [series for _ in range(10)]

        resp = self.client.post(
            "/api/trips/analyze/",
            {
                "origin": "Chicago, IL",
                "destination": "Milwaukee, WI",
                "departure_date": "2026-12-16",
                "departure_time": "08:00",
                "truck_weight_lbs": 45000,
                "checkpoint_interval_miles": 25,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        trip_id = resp.data["id"]

        list_resp = self.client.get("/api/trips/")
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.data["trips"]), 1)

        detail_resp = self.client.get(f"/api/trips/{trip_id}/?offset_hours=12")
        self.assertEqual(detail_resp.status_code, 200)
        self.assertEqual(detail_resp.data["analysis_payload"]["active_offset_hours"], 12)
