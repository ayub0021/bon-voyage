"""
Independent Weather & Truck-Load Risk Engine for BON VOYAGE.

Implements exact thresholds and truck-load safety overrides:
Hierarchy: Low (1) -> Moderate (2) -> High (3) -> Severe (4) -> No Travel (5)
Missing forecast data is classified explicitly as Unavailable (never safe).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


RISK_LOW = "Low"
RISK_MODERATE = "Moderate"
RISK_HIGH = "High"
RISK_SEVERE = "Severe"
RISK_NO_TRAVEL = "No Travel"
RISK_UNAVAILABLE = "Unavailable"

RISK_HIERARCHY: dict[str, int] = {
    RISK_LOW: 1,
    RISK_MODERATE: 2,
    RISK_HIGH: 3,
    RISK_SEVERE: 4,
    RISK_NO_TRAVEL: 5,
}

ORDERED_RISK_LEVELS = (
    RISK_LOW,
    RISK_MODERATE,
    RISK_HIGH,
    RISK_SEVERE,
    RISK_NO_TRAVEL,
)


@dataclass(frozen=True)
class RiskAssessment:
    risk_level: str
    risk_score: int | None
    forecast_available: bool
    component_risks: dict[str, str]
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "risk_level": self.risk_level,
            "risk_score": self.risk_score,
            "forecast_available": self.forecast_available,
            "component_risks": self.component_risks,
            "reasons": self.reasons,
        }


def max_risk(*levels: str) -> str:
    """Return the highest risk level according to the strict risk hierarchy."""
    valid = [lvl for lvl in levels if lvl in RISK_HIERARCHY]
    if not valid:
        return RISK_UNAVAILABLE
    return max(valid, key=lambda lvl: RISK_HIERARCHY[lvl])


def classify_wind_risk(wind_speed_mph: float) -> str:
    """
    Wind speed (mph):
    - Low: below 25 mph
    - Moderate: 25-34 mph (< 35)
    - High: 35-44 mph (< 45)
    - Severe: 45-54 mph (< 55)
    - No Travel: 55 mph or above (>= 55)
    """
    if wind_speed_mph < 25.0:
        return RISK_LOW
    if wind_speed_mph < 35.0:
        return RISK_MODERATE
    if wind_speed_mph < 45.0:
        return RISK_HIGH
    if wind_speed_mph < 55.0:
        return RISK_SEVERE
    return RISK_NO_TRAVEL


def classify_rain_risk(rainfall_in_hr: float) -> str:
    """
    Rainfall intensity (inches/hour):
    - Low: below 0.10
    - Moderate: 0.10-0.25
    - High: above 0.25 up to 0.50
    - Severe: above 0.50 up to 1.00
    - No Travel: above 1.00
    """
    if rainfall_in_hr < 0.10:
        return RISK_LOW
    if rainfall_in_hr <= 0.25:
        return RISK_MODERATE
    if rainfall_in_hr <= 0.50:
        return RISK_HIGH
    if rainfall_in_hr <= 1.00:
        return RISK_SEVERE
    return RISK_NO_TRAVEL


def classify_snow_risk(snowfall_in_hr: float) -> str:
    """
    Snowfall intensity (inches/hour):
    - Low: below 0.5
    - Moderate: 0.5-1.0
    - High: above 1.0 up to 2.0
    - Severe: above 2.0 up to 3.0
    - No Travel: above 3.0
    """
    if snowfall_in_hr < 0.5:
        return RISK_LOW
    if snowfall_in_hr <= 1.0:
        return RISK_MODERATE
    if snowfall_in_hr <= 2.0:
        return RISK_HIGH
    if snowfall_in_hr <= 3.0:
        return RISK_SEVERE
    return RISK_NO_TRAVEL


def classify_truck_load_wind_risk(wind_speed_mph: float, truck_weight_lbs: float) -> tuple[str, str | None]:
    """
    Additional truck-load rules:
    1. Wind speed >= 55 mph means No Travel for every load.
    2. Wind speed 45-54 mph (< 55) with load > 30,000 lb means No Travel.
    3. Wind speed 35-44 mph (< 45) with load > 40,000 lb means Severe.
    """
    base_wind = classify_wind_risk(wind_speed_mph)

    if wind_speed_mph >= 55.0:
        return RISK_NO_TRAVEL, f"Wind {wind_speed_mph:.1f} mph (>=55 mph) prohibits travel for all loads."

    if 45.0 <= wind_speed_mph < 55.0 and truck_weight_lbs > 30000.0:
        return (
            RISK_NO_TRAVEL,
            f"Wind {wind_speed_mph:.1f} mph (45-54 mph) with {truck_weight_lbs:,.0f} lb load (>30,000 lb) triggers No Travel.",
        )

    if 35.0 <= wind_speed_mph < 45.0 and truck_weight_lbs > 40000.0:
        return (
            RISK_SEVERE,
            f"Wind {wind_speed_mph:.1f} mph (35-44 mph) with {truck_weight_lbs:,.0f} lb load (>40,000 lb) escalates risk to Severe.",
        )

    return base_wind, None


def evaluate_checkpoint_risk(
    wind_speed_mph: float | None,
    rainfall_in_hr: float | None,
    snowfall_in_hr: float | None,
    truck_weight_lbs: float,
    forecast_available: bool = True,
) -> RiskAssessment:
    """
    Evaluate all weather conditions and truck-load restrictions for one checkpoint.
    Returns the highest applicable risk in Low -> Moderate -> High -> Severe -> No Travel.
    """
    if (
        not forecast_available
        or wind_speed_mph is None
        or rainfall_in_hr is None
        or snowfall_in_hr is None
    ):
        return RiskAssessment(
            risk_level=RISK_UNAVAILABLE,
            risk_score=None,
            forecast_available=False,
            component_risks={
                "wind": RISK_UNAVAILABLE,
                "rain": RISK_UNAVAILABLE,
                "snow": RISK_UNAVAILABLE,
                "load_wind": RISK_UNAVAILABLE,
            },
            reasons=["Weather forecast data unavailable for this checkpoint's arrival time."],
        )

    wind_val = max(0.0, float(wind_speed_mph))
    rain_val = max(0.0, float(rainfall_in_hr))
    snow_val = max(0.0, float(snowfall_in_hr))
    weight_val = float(truck_weight_lbs)

    wind_risk = classify_wind_risk(wind_val)
    rain_risk = classify_rain_risk(rain_val)
    snow_risk = classify_snow_risk(snow_val)
    load_wind_risk, load_reason = classify_truck_load_wind_risk(wind_val, weight_val)

    final_risk = max_risk(wind_risk, rain_risk, snow_risk, load_wind_risk)

    reasons: list[str] = []
    if RISK_HIERARCHY[wind_risk] > 1:
        reasons.append(f"Wind {wind_val:.1f} mph ({wind_risk})")
    if load_reason and load_wind_risk != wind_risk:
        reasons.append(load_reason)
    elif load_reason and wind_val >= 55.0:
        reasons.append(load_reason)
    if RISK_HIERARCHY[rain_risk] > 1:
        reasons.append(f"Rainfall {rain_val:.2f} in/hr ({rain_risk})")
    if RISK_HIERARCHY[snow_risk] > 1:
        reasons.append(f"Snowfall {snow_val:.2f} in/hr ({snow_risk})")
    if not reasons:
        reasons.append("All evaluated weather parameters are within Low-risk thresholds.")

    return RiskAssessment(
        risk_level=final_risk,
        risk_score=RISK_HIERARCHY[final_risk],
        forecast_available=True,
        component_risks={
            "wind": wind_risk,
            "rain": rain_risk,
            "snow": snow_risk,
            "load_wind": load_wind_risk,
        },
        reasons=reasons,
    )
