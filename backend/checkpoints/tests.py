import unittest
from datetime import datetime, timezone

from checkpoints.services import generate_route_checkpoints, haversine_miles


class CheckpointGenerationTests(unittest.TestCase):
    def _sample_corridor_coords(self):
        # Roughly ~50-mile east-west corridor near lat 41.88
        return [
            [-88.0, 41.88],
            [-87.5, 41.88],
            [-87.0, 41.88],
        ]

    def test_segment_miles_sum_equals_total_distance(self):
        coords = self._sample_corridor_coords()
        total_miles = haversine_miles(41.88, -88.0, 41.88, -87.0)
        total_meters = total_miles / 0.000621371192237334
        departure = datetime(2026, 12, 16, 8, 0, tzinfo=timezone.utc)

        for interval in (10, 25, 50):
            cps = generate_route_checkpoints(
                coordinates=coords,
                total_distance_meters=total_meters,
                total_duration_seconds=3600.0,
                departure_dt=departure,
                interval_miles=interval,
            )
            self.assertGreaterEqual(len(cps), 2)
            self.assertTrue(cps[0].is_origin)
            self.assertTrue(cps[-1].is_destination)
            self.assertAlmostEqual(cps[0].distance_from_origin_miles, 0.0, places=2)
            self.assertAlmostEqual(
                sum(cp.segment_miles for cp in cps),
                total_miles,
                places=2,
            )

    def test_non_constant_speed_uses_step_durations(self):
        coords = self._sample_corridor_coords()
        half_miles = haversine_miles(41.88, -88.0, 41.88, -87.5)
        total_miles = half_miles * 2.0
        total_meters = total_miles / 0.000621371192237334

        # Step 1 (first half): 2700s (slow urban congestion)
        # Step 2 (second half): 900s (fast open highway)
        steps = [
            {"distance": total_meters / 2, "duration": 2700.0, "way_points": [0, 1]},
            {"distance": total_meters / 2, "duration": 900.0, "way_points": [1, 2]},
        ]
        departure = datetime(2026, 12, 16, 8, 0, tzinfo=timezone.utc)
        cps = generate_route_checkpoints(
            coordinates=coords,
            total_distance_meters=total_meters,
            total_duration_seconds=3600.0,
            departure_dt=departure,
            interval_miles=25,
            steps=steps,
        )
        # Midpoint ~25 miles is near vertex 1 (~half_miles ~ 25.7 mi), so ETA must be ~2600s, NOT 1800s!
        midpoint_cp = cps[1]
        self.assertGreater(midpoint_cp.eta_seconds_from_departure, 2300.0)
        self.assertAlmostEqual(cps[-1].eta_seconds_from_departure, 3600.0, places=1)

    def test_invalid_interval_rejected(self):
        coords = self._sample_corridor_coords()
        with self.assertRaises(ValueError):
            generate_route_checkpoints(
                coordinates=coords,
                total_distance_meters=50000.0,
                total_duration_seconds=2000.0,
                departure_dt=datetime(2026, 12, 16, 8, 0, tzinfo=timezone.utc),
                interval_miles=15,
            )
