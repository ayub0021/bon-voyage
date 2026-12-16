"""Route risk aggregation (distance-weighted) and recommendation engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from risk_engine.engine import (
    RISK_HIGH,
    RISK_HIERARCHY,
    RISK_LOW,
    RISK_MODERATE,
    RISK_NO_TRAVEL,
    RISK_SEVERE,
    RISK_UNAVAILABLE,
    max_risk,
)


@dataclass
class RouteRiskSummary:
    route_id: str
    route_name: str
    total_distance_miles: float
    estimated_duration_seconds: float
    estimated_duration_minutes: float
    checkpoint_count: int
    low_risk_checkpoints: int
    moderate_risk_checkpoints: int
    high_risk_checkpoints: int
    severe_risk_checkpoints: int
    no_travel_checkpoints: int
    unavailable_checkpoints: int
    severe_risk_miles: float
    high_risk_miles: float
    no_travel_miles: float
    covered_miles: float
    unavailable_miles: float
    forecast_coverage_pct: float
    average_risk_score: float | None
    overall_route_risk: str
    is_safe_for_travel: bool
    has_incomplete_forecast: bool
    safety_warnings: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "route_id": self.route_id,
            "route_name": self.route_name,
            "total_distance_miles": round(self.total_distance_miles, 2),
            "estimated_duration_seconds": round(self.estimated_duration_seconds, 1),
            "estimated_duration_minutes": round(self.estimated_duration_minutes, 1),
            "checkpoint_count": self.checkpoint_count,
            "low_risk_checkpoints": self.low_risk_checkpoints,
            "moderate_risk_checkpoints": self.moderate_risk_checkpoints,
            "high_risk_checkpoints": self.high_risk_checkpoints,
            "severe_risk_checkpoints": self.severe_risk_checkpoints,
            "no_travel_checkpoints": self.no_travel_checkpoints,
            "unavailable_checkpoints": self.unavailable_checkpoints,
            "severe_risk_miles": round(self.severe_risk_miles, 2),
            "high_risk_miles": round(self.high_risk_miles, 2),
            "no_travel_miles": round(self.no_travel_miles, 2),
            "covered_miles": round(self.covered_miles, 2),
            "unavailable_miles": round(self.unavailable_miles, 2),
            "forecast_coverage_pct": round(self.forecast_coverage_pct, 1),
            "average_risk_score": (
                round(self.average_risk_score, 3) if self.average_risk_score is not None else None
            ),
            "overall_route_risk": self.overall_route_risk,
            "is_safe_for_travel": self.is_safe_for_travel,
            "has_incomplete_forecast": self.has_incomplete_forecast,
            "safety_warnings": self.safety_warnings,
        }


def summarize_route_risk(
    route_id: str,
    route_name: str,
    total_distance_miles: float,
    estimated_duration_seconds: float,
    evaluated_checkpoints: list[dict[str, Any]],
) -> RouteRiskSummary:
    """
    Aggregate distance-weighted weather risk across all checkpoints on a route.
    Missing forecast data is tracked separately and NEVER counted as safe weather.
    """
    counts = {
        RISK_LOW: 0,
        RISK_MODERATE: 0,
        RISK_HIGH: 0,
        RISK_SEVERE: 0,
        RISK_NO_TRAVEL: 0,
        RISK_UNAVAILABLE: 0,
    }

    severe_miles = 0.0
    high_miles = 0.0
    no_travel_miles = 0.0
    covered_miles = 0.0
    unavailable_miles = 0.0
    weighted_score_sum = 0.0

    observed_levels: list[str] = []

    for cp in evaluated_checkpoints:
        seg_miles = float(cp.get("segment_miles", 0.0))
        risk_info = cp.get("risk") or {}
        level = risk_info.get("risk_level", RISK_UNAVAILABLE)
        score = risk_info.get("risk_score")
        forecast_available = bool(risk_info.get("forecast_available", False))

        if not forecast_available or level == RISK_UNAVAILABLE or score is None:
            counts[RISK_UNAVAILABLE] += 1
            unavailable_miles += seg_miles
            continue

        counts[level] = counts.get(level, 0) + 1
        observed_levels.append(level)
        covered_miles += seg_miles
        weighted_score_sum += float(score) * seg_miles

        if level == RISK_SEVERE:
            severe_miles += seg_miles
        elif level == RISK_HIGH:
            high_miles += seg_miles
        elif level == RISK_NO_TRAVEL:
            no_travel_miles += seg_miles

    total_seg_miles = covered_miles + unavailable_miles
    denom_miles = total_seg_miles if total_seg_miles > 0 else total_distance_miles
    coverage_pct = (covered_miles / denom_miles * 100.0) if denom_miles > 0 else 0.0
    avg_risk = (weighted_score_sum / covered_miles) if covered_miles > 0 else None

    if counts[RISK_NO_TRAVEL] > 0:
        overall_risk = RISK_NO_TRAVEL
    elif not observed_levels:
        overall_risk = RISK_UNAVAILABLE
    else:
        overall_risk = max_risk(*observed_levels)

    has_incomplete = counts[RISK_UNAVAILABLE] > 0
    is_safe = counts[RISK_NO_TRAVEL] == 0 and covered_miles > 0

    warnings: list[str] = []
    if counts[RISK_NO_TRAVEL] > 0:
        warnings.append(
            f"Unsafe for travel: {counts[RISK_NO_TRAVEL]} checkpoint(s) ({no_travel_miles:.1f} mi) trigger No Travel conditions."
        )
    if has_incomplete:
        warnings.append(
            f"Incomplete weather coverage: {counts[RISK_UNAVAILABLE]} checkpoint(s) ({unavailable_miles:.1f} mi) lack forecast data and are not treated as safe."
        )

    return RouteRiskSummary(
        route_id=route_id,
        route_name=route_name,
        total_distance_miles=total_distance_miles,
        estimated_duration_seconds=estimated_duration_seconds,
        estimated_duration_minutes=estimated_duration_seconds / 60.0,
        checkpoint_count=len(evaluated_checkpoints),
        low_risk_checkpoints=counts[RISK_LOW],
        moderate_risk_checkpoints=counts[RISK_MODERATE],
        high_risk_checkpoints=counts[RISK_HIGH],
        severe_risk_checkpoints=counts[RISK_SEVERE],
        no_travel_checkpoints=counts[RISK_NO_TRAVEL],
        unavailable_checkpoints=counts[RISK_UNAVAILABLE],
        severe_risk_miles=severe_miles,
        high_risk_miles=high_miles,
        no_travel_miles=no_travel_miles,
        covered_miles=covered_miles,
        unavailable_miles=unavailable_miles,
        forecast_coverage_pct=coverage_pct,
        average_risk_score=avg_risk,
        overall_route_risk=overall_risk,
        is_safe_for_travel=is_safe,
        has_incomplete_forecast=has_incomplete,
        safety_warnings=warnings,
    )


@dataclass
class RecommendationResult:
    recommended_route_id: str | None
    recommended_route_name: str | None
    no_safe_route: bool
    insufficient_forecast_data: bool
    explanation: str
    ranked_route_ids: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "recommended_route_id": self.recommended_route_id,
            "recommended_route_name": self.recommended_route_name,
            "no_safe_route": self.no_safe_route,
            "insufficient_forecast_data": self.insufficient_forecast_data,
            "explanation": self.explanation,
            "ranked_route_ids": self.ranked_route_ids,
        }


def recommend_best_route(summaries: list[RouteRiskSummary]) -> RecommendationResult:
    """
    Recommend the safest route in exact priority order:
    1. Fewest Severe-risk miles
    2. Fewest High-risk miles
    3. Lowest average risk score
    4. Shortest travel time

    Routes containing No Travel conditions are flagged unsafe and excluded from safe
    recommendations. Missing weather data is never treated as safe.
    """
    if not summaries:
        return RecommendationResult(
            recommended_route_id=None,
            recommended_route_name=None,
            no_safe_route=True,
            insufficient_forecast_data=True,
            explanation="No routes were available to evaluate.",
            ranked_route_ids=[],
        )

    unsafe_routes = [s for s in summaries if s.no_travel_checkpoints > 0]
    safe_with_data = [
        s for s in summaries if s.no_travel_checkpoints == 0 and s.covered_miles > 0
    ]
    no_data_routes = [
        s for s in summaries if s.no_travel_checkpoints == 0 and s.covered_miles <= 0
    ]

    # Prefer routes with >= 50% forecast coverage when available so missing data isn't treated as safe
    sufficient_safe = [s for s in safe_with_data if s.forecast_coverage_pct >= 50.0]
    candidates = sufficient_safe if sufficient_safe else safe_with_data

    def sort_key(s: RouteRiskSummary) -> tuple[float, float, float, float, float, float]:
        return (
            round(s.severe_risk_miles, 4),
            round(s.high_risk_miles, 4),
            round(s.average_risk_score if s.average_risk_score is not None else 999.0, 4),
            round(s.estimated_duration_seconds, 2),
            round(s.unavailable_miles, 4),
            round(s.total_distance_miles, 4),
        )

    if not candidates:
        if unsafe_routes and len(unsafe_routes) == len(summaries):
            ranked_unsafe = sorted(
                unsafe_routes,
                key=lambda s: (
                    round(s.no_travel_miles, 4),
                    round(s.severe_risk_miles, 4),
                    round(s.high_risk_miles, 4),
                    round(s.estimated_duration_seconds, 2),
                ),
            )
            details = "; ".join(
                f"{r.route_name} ({r.no_travel_checkpoints} No Travel checkpoint(s), {r.no_travel_miles:.1f} mi)"
                for r in ranked_unsafe
            )
            return RecommendationResult(
                recommended_route_id=None,
                recommended_route_name=None,
                no_safe_route=True,
                insufficient_forecast_data=False,
                explanation=(
                    "No route is currently suitable for travel. Every available route contains "
                    f"No Travel weather or truck-load restriction conditions: {details}."
                ),
                ranked_route_ids=[r.route_id for r in ranked_unsafe],
            )

        return RecommendationResult(
            recommended_route_id=None,
            recommended_route_name=None,
            no_safe_route=False,
            insufficient_forecast_data=True,
            explanation=(
                "Weather forecast data is unavailable for the requested departure window across "
                "all candidate routes. Missing forecast data is not treated as safe weather."
            ),
            ranked_route_ids=[s.route_id for s in summaries],
        )

    ranked_safe = sorted(candidates, key=sort_key)
    remainder_safe = sorted(
        [s for s in safe_with_data if s not in ranked_safe],
        key=sort_key,
    )
    ranked_unsafe = sorted(
        unsafe_routes,
        key=lambda s: (
            round(s.no_travel_miles, 4),
            round(s.severe_risk_miles, 4),
            round(s.estimated_duration_seconds, 2),
        ),
    )
    all_ranked = ranked_safe + remainder_safe + no_data_routes + ranked_unsafe

    winner = ranked_safe[0]
    duration_hrs = winner.estimated_duration_minutes / 60.0

    reasons: list[str] = [
        f"{winner.route_name} is recommended as the safest available option",
        (
            f"with {winner.severe_risk_miles:.1f} severe-risk mi, "
            f"{winner.high_risk_miles:.1f} high-risk mi, "
            f"average risk score {winner.average_risk_score:.2f}/5, "
            f"and {duration_hrs:.1f} hr ({winner.estimated_duration_minutes:.0f} min) travel time"
        ),
    ]

    comparisons: list[str] = []
    for alt in ranked_safe[1:]:
        if round(winner.severe_risk_miles, 2) < round(alt.severe_risk_miles, 2):
            comparisons.append(
                f"fewer severe-risk miles than {alt.route_name} ({winner.severe_risk_miles:.1f} vs {alt.severe_risk_miles:.1f} mi)"
            )
        elif round(winner.high_risk_miles, 2) < round(alt.high_risk_miles, 2):
            comparisons.append(
                f"fewer high-risk miles than {alt.route_name} ({winner.high_risk_miles:.1f} vs {alt.high_risk_miles:.1f} mi)"
            )
        elif (winner.average_risk_score or 0) < (alt.average_risk_score or 0):
            comparisons.append(
                f"lower average risk score than {alt.route_name} ({winner.average_risk_score:.2f} vs {alt.average_risk_score:.2f})"
            )
        else:
            comparisons.append(
                f"shorter travel time than {alt.route_name} ({winner.estimated_duration_minutes:.0f} vs {alt.estimated_duration_minutes:.0f} min)"
            )

    if unsafe_routes:
        excluded_names = ", ".join(r.route_name for r in unsafe_routes)
        comparisons.append(f"excluded unsafe No Travel route(s): {excluded_names}")

    explanation = " ".join(reasons) + "."
    if comparisons:
        explanation += " Selection factors: " + "; ".join(comparisons) + "."
    if winner.has_incomplete_forecast:
        explanation += (
            f" Note: {winner.forecast_coverage_pct:.0f}% of route miles have forecast coverage; "
            f"{winner.unavailable_miles:.1f} mi lack forecast data."
        )

    return RecommendationResult(
        recommended_route_id=winner.route_id,
        recommended_route_name=winner.route_name,
        no_safe_route=False,
        insufficient_forecast_data=False,
        explanation=explanation,
        ranked_route_ids=[r.route_id for r in all_ranked],
    )
