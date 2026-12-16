import unittest

from recommendations.services import (
    RouteRiskSummary,
    recommend_best_route,
    summarize_route_risk,
)
from risk_engine.engine import (
    RISK_HIGH,
    RISK_LOW,
    RISK_MODERATE,
    RISK_NO_TRAVEL,
    RISK_SEVERE,
    RISK_UNAVAILABLE,
)


def _cp(seg_miles: float, level: str, score: int | None):
    return {
        "segment_miles": seg_miles,
        "risk": {
            "risk_level": level,
            "risk_score": score,
            "forecast_available": level != RISK_UNAVAILABLE and score is not None,
        },
    }


class RecommendationTests(unittest.TestCase):
    def test_distance_weighted_summary_and_missing_data_not_safe(self):
        cps = [
            _cp(50.0, RISK_LOW, 1),
            _cp(25.0, RISK_HIGH, 3),
            _cp(25.0, RISK_UNAVAILABLE, None),
        ]
        summary = summarize_route_risk("route-1", "Route A", 100.0, 7200.0, cps)
        self.assertAlmostEqual(summary.covered_miles, 75.0)
        self.assertAlmostEqual(summary.unavailable_miles, 25.0)
        self.assertAlmostEqual(summary.high_risk_miles, 25.0)
        # Weighted average over covered 75 miles: (50*1 + 25*3)/75 = 125/75 = 1.667
        self.assertAlmostEqual(summary.average_risk_score, 125.0 / 75.0, places=3)
        self.assertTrue(summary.has_incomplete_forecast)

    def test_priority_1_fewest_severe_miles_wins(self):
        r1 = RouteRiskSummary(
            "route-1", "Route A", 200, 10000, 166.7, 5, 3, 1, 0, 1, 0, 0,
            severe_risk_miles=20.0, high_risk_miles=0.0, no_travel_miles=0.0,
            covered_miles=200.0, unavailable_miles=0.0, forecast_coverage_pct=100.0,
            average_risk_score=1.4, overall_route_risk=RISK_SEVERE,
            is_safe_for_travel=True, has_incomplete_forecast=False, safety_warnings=[],
        )
        r2 = RouteRiskSummary(
            "route-2", "Route B", 220, 14000, 233.3, 5, 1, 2, 2, 0, 0, 0,
            severe_risk_miles=0.0, high_risk_miles=40.0, no_travel_miles=0.0,
            covered_miles=220.0, unavailable_miles=0.0, forecast_coverage_pct=100.0,
            average_risk_score=2.2, overall_route_risk=RISK_HIGH,
            is_safe_for_travel=True, has_incomplete_forecast=False, safety_warnings=[],
        )
        rec = recommend_best_route([r1, r2])
        self.assertEqual(rec.recommended_route_id, "route-2")

    def test_priority_2_fewest_high_miles_wins_when_severe_tied(self):
        r1 = RouteRiskSummary(
            "route-1", "Route A", 200, 10000, 166.7, 5, 3, 0, 2, 0, 0, 0,
            severe_risk_miles=0.0, high_risk_miles=30.0, no_travel_miles=0.0,
            covered_miles=200.0, unavailable_miles=0.0, forecast_coverage_pct=100.0,
            average_risk_score=1.3, overall_route_risk=RISK_HIGH,
            is_safe_for_travel=True, has_incomplete_forecast=False, safety_warnings=[],
        )
        r2 = RouteRiskSummary(
            "route-2", "Route B", 210, 12000, 200.0, 5, 2, 2, 1, 0, 0, 0,
            severe_risk_miles=0.0, high_risk_miles=10.0, no_travel_miles=0.0,
            covered_miles=210.0, unavailable_miles=0.0, forecast_coverage_pct=100.0,
            average_risk_score=1.7, overall_route_risk=RISK_HIGH,
            is_safe_for_travel=True, has_incomplete_forecast=False, safety_warnings=[],
        )
        rec = recommend_best_route([r1, r2])
        self.assertEqual(rec.recommended_route_id, "route-2")

    def test_priority_3_lowest_avg_risk_wins_when_severe_and_high_tied(self):
        r1 = RouteRiskSummary(
            "route-1", "Route A", 200, 9000, 150.0, 5, 1, 4, 0, 0, 0, 0,
            severe_risk_miles=0.0, high_risk_miles=0.0, no_travel_miles=0.0,
            covered_miles=200.0, unavailable_miles=0.0, forecast_coverage_pct=100.0,
            average_risk_score=1.8, overall_route_risk=RISK_MODERATE,
            is_safe_for_travel=True, has_incomplete_forecast=False, safety_warnings=[],
        )
        r2 = RouteRiskSummary(
            "route-2", "Route B", 210, 11000, 183.3, 5, 4, 1, 0, 0, 0, 0,
            severe_risk_miles=0.0, high_risk_miles=0.0, no_travel_miles=0.0,
            covered_miles=210.0, unavailable_miles=0.0, forecast_coverage_pct=100.0,
            average_risk_score=1.2, overall_route_risk=RISK_MODERATE,
            is_safe_for_travel=True, has_incomplete_forecast=False, safety_warnings=[],
        )
        rec = recommend_best_route([r1, r2])
        self.assertEqual(rec.recommended_route_id, "route-2")

    def test_priority_4_shortest_travel_time_wins_when_all_risks_tied(self):
        r1 = RouteRiskSummary(
            "route-1", "Route A", 200, 12000, 200.0, 5, 5, 0, 0, 0, 0, 0,
            severe_risk_miles=0.0, high_risk_miles=0.0, no_travel_miles=0.0,
            covered_miles=200.0, unavailable_miles=0.0, forecast_coverage_pct=100.0,
            average_risk_score=1.0, overall_route_risk=RISK_LOW,
            is_safe_for_travel=True, has_incomplete_forecast=False, safety_warnings=[],
        )
        r2 = RouteRiskSummary(
            "route-2", "Route B", 205, 9600, 160.0, 5, 5, 0, 0, 0, 0, 0,
            severe_risk_miles=0.0, high_risk_miles=0.0, no_travel_miles=0.0,
            covered_miles=205.0, unavailable_miles=0.0, forecast_coverage_pct=100.0,
            average_risk_score=1.0, overall_route_risk=RISK_LOW,
            is_safe_for_travel=True, has_incomplete_forecast=False, safety_warnings=[],
        )
        rec = recommend_best_route([r1, r2])
        self.assertEqual(rec.recommended_route_id, "route-2")

    def test_no_travel_route_excluded_and_all_no_travel_flagged(self):
        unsafe = RouteRiskSummary(
            "route-1", "Route A", 150, 7200, 120.0, 4, 3, 0, 0, 0, 1, 0,
            severe_risk_miles=0.0, high_risk_miles=0.0, no_travel_miles=25.0,
            covered_miles=150.0, unavailable_miles=0.0, forecast_coverage_pct=100.0,
            average_risk_score=2.0, overall_route_risk=RISK_NO_TRAVEL,
            is_safe_for_travel=False, has_incomplete_forecast=False, safety_warnings=[],
        )
        safe = RouteRiskSummary(
            "route-2", "Route B", 180, 9000, 150.0, 4, 2, 2, 0, 0, 0, 0,
            severe_risk_miles=0.0, high_risk_miles=0.0, no_travel_miles=0.0,
            covered_miles=180.0, unavailable_miles=0.0, forecast_coverage_pct=100.0,
            average_risk_score=1.5, overall_route_risk=RISK_MODERATE,
            is_safe_for_travel=True, has_incomplete_forecast=False, safety_warnings=[],
        )
        rec = recommend_best_route([unsafe, safe])
        self.assertEqual(rec.recommended_route_id, "route-2")
        self.assertFalse(rec.no_safe_route)

        # If all routes contain No Travel
        unsafe2 = RouteRiskSummary(
            "route-2", "Route B", 180, 9000, 150.0, 4, 2, 1, 0, 0, 1, 0,
            severe_risk_miles=0.0, high_risk_miles=0.0, no_travel_miles=35.0,
            covered_miles=180.0, unavailable_miles=0.0, forecast_coverage_pct=100.0,
            average_risk_score=2.2, overall_route_risk=RISK_NO_TRAVEL,
            is_safe_for_travel=False, has_incomplete_forecast=False, safety_warnings=[],
        )
        rec_none = recommend_best_route([unsafe, unsafe2])
        self.assertIsNone(rec_none.recommended_route_id)
        self.assertTrue(rec_none.no_safe_route)
        self.assertIn("No route is currently suitable for travel", rec_none.explanation)
