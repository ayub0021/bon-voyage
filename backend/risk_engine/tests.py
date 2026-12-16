import unittest

from risk_engine.engine import (
    RISK_HIGH,
    RISK_LOW,
    RISK_MODERATE,
    RISK_NO_TRAVEL,
    RISK_SEVERE,
    RISK_UNAVAILABLE,
    classify_rain_risk,
    classify_snow_risk,
    classify_truck_load_wind_risk,
    classify_wind_risk,
    evaluate_checkpoint_risk,
)


class RiskEngineThresholdTests(unittest.TestCase):
    def test_wind_boundaries(self):
        self.assertEqual(classify_wind_risk(0.0), RISK_LOW)
        self.assertEqual(classify_wind_risk(24.99), RISK_LOW)
        self.assertEqual(classify_wind_risk(25.0), RISK_MODERATE)
        self.assertEqual(classify_wind_risk(34.0), RISK_MODERATE)
        self.assertEqual(classify_wind_risk(34.99), RISK_MODERATE)
        self.assertEqual(classify_wind_risk(35.0), RISK_HIGH)
        self.assertEqual(classify_wind_risk(44.0), RISK_HIGH)
        self.assertEqual(classify_wind_risk(44.99), RISK_HIGH)
        self.assertEqual(classify_wind_risk(45.0), RISK_SEVERE)
        self.assertEqual(classify_wind_risk(54.0), RISK_SEVERE)
        self.assertEqual(classify_wind_risk(54.99), RISK_SEVERE)
        self.assertEqual(classify_wind_risk(55.0), RISK_NO_TRAVEL)
        self.assertEqual(classify_wind_risk(80.0), RISK_NO_TRAVEL)

    def test_rain_boundaries(self):
        self.assertEqual(classify_rain_risk(0.0), RISK_LOW)
        self.assertEqual(classify_rain_risk(0.099), RISK_LOW)
        self.assertEqual(classify_rain_risk(0.10), RISK_MODERATE)
        self.assertEqual(classify_rain_risk(0.25), RISK_MODERATE)
        self.assertEqual(classify_rain_risk(0.251), RISK_HIGH)
        self.assertEqual(classify_rain_risk(0.50), RISK_HIGH)
        self.assertEqual(classify_rain_risk(0.501), RISK_SEVERE)
        self.assertEqual(classify_rain_risk(1.00), RISK_SEVERE)
        self.assertEqual(classify_rain_risk(1.001), RISK_NO_TRAVEL)

    def test_snow_boundaries(self):
        self.assertEqual(classify_snow_risk(0.0), RISK_LOW)
        self.assertEqual(classify_snow_risk(0.499), RISK_LOW)
        self.assertEqual(classify_snow_risk(0.50), RISK_MODERATE)
        self.assertEqual(classify_snow_risk(1.00), RISK_MODERATE)
        self.assertEqual(classify_snow_risk(1.01), RISK_HIGH)
        self.assertEqual(classify_snow_risk(2.00), RISK_HIGH)
        self.assertEqual(classify_snow_risk(2.01), RISK_SEVERE)
        self.assertEqual(classify_snow_risk(3.00), RISK_SEVERE)
        self.assertEqual(classify_snow_risk(3.01), RISK_NO_TRAVEL)

    def test_truck_load_rule_1_55mph_all_loads(self):
        for weight in (5000, 30000, 40000, 80000):
            level, _ = classify_truck_load_wind_risk(55.0, weight)
            self.assertEqual(level, RISK_NO_TRAVEL)

    def test_truck_load_rule_2_45_to_54mph_over_30000lb(self):
        # At exactly 30,000 lb -> Severe (not > 30,000)
        level_at_limit, _ = classify_truck_load_wind_risk(45.0, 30000.0)
        self.assertEqual(level_at_limit, RISK_SEVERE)

        # Above 30,000 lb -> No Travel
        level_over, _ = classify_truck_load_wind_risk(45.0, 30001.0)
        self.assertEqual(level_over, RISK_NO_TRAVEL)
        level_upper, _ = classify_truck_load_wind_risk(54.0, 42000.0)
        self.assertEqual(level_upper, RISK_NO_TRAVEL)

    def test_truck_load_rule_3_35_to_44mph_over_40000lb(self):
        # At exactly 40,000 lb -> High (not > 40,000)
        level_at_limit, _ = classify_truck_load_wind_risk(35.0, 40000.0)
        self.assertEqual(level_at_limit, RISK_HIGH)

        # Above 40,000 lb -> Severe
        level_over, _ = classify_truck_load_wind_risk(35.0, 40001.0)
        self.assertEqual(level_over, RISK_SEVERE)
        level_upper, _ = classify_truck_load_wind_risk(44.0, 65000.0)
        self.assertEqual(level_upper, RISK_SEVERE)

    def test_highest_risk_wins_in_combined_conditions(self):
        # Wind Moderate (26 mph), Rain High (0.40), Snow Severe (2.5) -> Severe
        assessment = evaluate_checkpoint_risk(
            wind_speed_mph=26.0,
            rainfall_in_hr=0.40,
            snowfall_in_hr=2.50,
            truck_weight_lbs=25000.0,
        )
        self.assertEqual(assessment.risk_level, RISK_SEVERE)
        self.assertEqual(assessment.risk_score, 4)

        # Wind High + >40k load (Severe), Rain >1.0 (No Travel) -> No Travel
        assessment2 = evaluate_checkpoint_risk(
            wind_speed_mph=38.0,
            rainfall_in_hr=1.10,
            snowfall_in_hr=0.0,
            truck_weight_lbs=45000.0,
        )
        self.assertEqual(assessment2.risk_level, RISK_NO_TRAVEL)
        self.assertEqual(assessment2.risk_score, 5)

    def test_unavailable_forecast_is_never_safe(self):
        assessment = evaluate_checkpoint_risk(
            wind_speed_mph=None,
            rainfall_in_hr=0.0,
            snowfall_in_hr=0.0,
            truck_weight_lbs=20000.0,
            forecast_available=False,
        )
        self.assertEqual(assessment.risk_level, RISK_UNAVAILABLE)
        self.assertIsNone(assessment.risk_score)
        self.assertFalse(assessment.forecast_available)
