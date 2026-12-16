/**
 * DEMO DATA — Strictly labeled preview dataset for UI verification when the Django
 * backend is not running in the sandbox environment. Never presented as live routing
 * or live weather data.
 */

function classifyWind(w) {
  if (w < 25) return 'Low';
  if (w < 35) return 'Moderate';
  if (w < 45) return 'High';
  if (w < 55) return 'Severe';
  return 'No Travel';
}

function classifyRain(r) {
  if (r < 0.1) return 'Low';
  if (r <= 0.25) return 'Moderate';
  if (r <= 0.5) return 'High';
  if (r <= 1.0) return 'Severe';
  return 'No Travel';
}

function classifySnow(s) {
  if (s < 0.5) return 'Low';
  if (s <= 1.0) return 'Moderate';
  if (s <= 2.0) return 'High';
  if (s <= 3.0) return 'Severe';
  return 'No Travel';
}

const SCORE = { Low: 1, Moderate: 2, High: 3, Severe: 4, 'No Travel': 5 };

function evaluateDemoRisk(wind, rain, snow, weight) {
  const windRisk = classifyWind(wind);
  const rainRisk = classifyRain(rain);
  const snowRisk = classifySnow(snow);
  let loadWind = windRisk;
  const reasons = [];

  if (wind >= 55) {
    loadWind = 'No Travel';
    reasons.push(`Wind ${wind.toFixed(1)} mph (>=55 mph) prohibits travel for all loads.`);
  } else if (wind >= 45 && weight > 30000) {
    loadWind = 'No Travel';
    reasons.push(`Wind ${wind.toFixed(1)} mph (45-54 mph) with ${weight.toLocaleString()} lb load (>30,000 lb) triggers No Travel.`);
  } else if (wind >= 35 && weight > 40000) {
    loadWind = 'Severe';
    reasons.push(`Wind ${wind.toFixed(1)} mph (35-44 mph) with ${weight.toLocaleString()} lb load (>40,000 lb) escalates risk to Severe.`);
  }

  const all = [windRisk, rainRisk, snowRisk, loadWind];
  const finalLevel = all.reduce((best, cur) => (SCORE[cur] > SCORE[best] ? cur : best), 'Low');

  if (SCORE[windRisk] > 1 && reasons.length === 0) reasons.push(`Wind ${wind.toFixed(1)} mph (${windRisk})`);
  if (SCORE[rainRisk] > 1) reasons.push(`Rainfall ${rain.toFixed(2)} in/hr (${rainRisk})`);
  if (SCORE[snowRisk] > 1) reasons.push(`Snowfall ${snow.toFixed(2)} in/hr (${snowRisk})`);
  if (reasons.length === 0) reasons.push('All evaluated weather parameters are within Low-risk thresholds.');

  return {
    risk_level: finalLevel,
    risk_score: SCORE[finalLevel],
    forecast_available: true,
    component_risks: {
      wind: windRisk,
      rain: rainRisk,
      snow: snowRisk,
      load_wind: loadWind,
    },
    reasons,
  };
}

function interpolateLine(waypoints, totalMiles, intervalMiles, departureMs, totalDurationSec, routeSeed, weight) {
  const checkpoints = [];
  const distances = [0];
  for (let d = intervalMiles; d < totalMiles - 0.25; d += intervalMiles) {
    distances.push(d);
  }
  distances.push(totalMiles);

  const count = distances.length;
  for (let idx = 0; idx < count; idx++) {
    const dist = distances[idx];
    const ratio = totalMiles > 0 ? dist / totalMiles : 0;
    const scaledIdx = ratio * (waypoints.length - 1);
    const lo = Math.floor(scaledIdx);
    const hi = Math.min(waypoints.length - 1, lo + 1);
    const frac = scaledIdx - lo;

    const lat = waypoints[lo][0] + (waypoints[hi][0] - waypoints[lo][0]) * frac;
    const lon = waypoints[lo][1] + (waypoints[hi][1] - waypoints[lo][1]) * frac;

    const segStart = idx === 0 ? 0 : (distances[idx - 1] + dist) / 2;
    const segEnd = idx === count - 1 ? totalMiles : (dist + distances[idx + 1]) / 2;
    const segMiles = Math.max(0, segEnd - segStart);
    const etaSec = totalDurationSec * ratio;

    checkpoints.push({
      index: idx,
      lat: Number(lat.toFixed(6)),
      lon: Number(lon.toFixed(6)),
      distance_from_origin_miles: Number(dist.toFixed(2)),
      segment_miles: Number(segMiles.toFixed(2)),
      eta_seconds_from_departure: Number(etaSec.toFixed(1)),
      estimated_arrival_time: new Date(departureMs + etaSec * 1000).toISOString(),
      is_origin: idx === 0,
      is_destination: idx === count - 1,
      _routeSeed: routeSeed,
    });
  }
  return { checkpoints, weight };
}

function synthesizeWeatherForOffset(routeSeed, cpIdx, offsetHours) {
  // Deterministic realistic storm front moving eastward over 48 hours
  const stormCenter = (offsetHours - 14) * 0.45;
  const distFromFront = Math.abs(cpIdx - (4 + stormCenter));

  if (routeSeed === 0) {
    // Route A: Direct corridor hits peak crosswinds between +6h and +20h
    const wind = Math.max(12, 48 - distFromFront * 7.5 - Math.max(0, offsetHours - 24) * 0.6);
    const rain = distFromFront < 2.2 && offsetHours >= 4 && offsetHours <= 22 ? 0.42 - distFromFront * 0.1 : 0.03;
    const snow = offsetHours >= 26 && distFromFront < 2.5 ? 0.6 : 0.0;
    return { wind: Number(wind.toFixed(1)), rain: Number(Math.max(0, rain).toFixed(2)), snow: Number(Math.max(0, snow).toFixed(2)), temp: 34 };
  }
  if (routeSeed === 1) {
    // Route B: Southern bypass avoids worst wind core during +6h..+22h, gets moderate snow later (+28h..+40h)
    const wind = Math.max(10, 29 - distFromFront * 2.5 + (offsetHours > 30 ? 8 : 0));
    const rain = offsetHours >= 8 && offsetHours <= 18 && distFromFront < 2.0 ? 0.16 : 0.02;
    const snow = offsetHours >= 28 && offsetHours <= 42 && distFromFront < 2.8 ? 1.35 : 0.0;
    return { wind: Number(wind.toFixed(1)), rain: Number(Math.max(0, rain).toFixed(2)), snow: Number(Math.max(0, snow).toFixed(2)), temp: 31 };
  }
  // Route C: Western corridor experiences severe gusts early (+0h..+14h), clears cleanly after +24h
  const wind = Math.max(11, 56 - offsetHours * 1.4 - distFromFront * 3.5);
  const rain = offsetHours < 10 && distFromFront < 2.0 ? 0.58 : 0.04;
  const snow = 0.0;
  return { wind: Number(wind.toFixed(1)), rain: Number(Math.max(0, rain).toFixed(2)), snow: Number(Math.max(0, snow).toFixed(2)), temp: 37 };
}

function summarizeDemoRoute(routeId, routeName, totalMiles, durSec, cps) {
  const counts = { Low: 0, Moderate: 0, High: 0, Severe: 0, 'No Travel': 0, Unavailable: 0 };
  let severeMiles = 0;
  let highMiles = 0;
  let noTravelMiles = 0;
  let weightedSum = 0;
  let maxLvl = 'Low';

  for (const cp of cps) {
    const lvl = cp.risk.risk_level;
    counts[lvl]++;
    weightedSum += cp.risk.risk_score * cp.segment_miles;
    if (lvl === 'Severe') severeMiles += cp.segment_miles;
    if (lvl === 'High') highMiles += cp.segment_miles;
    if (lvl === 'No Travel') noTravelMiles += cp.segment_miles;
    if (SCORE[lvl] > SCORE[maxLvl]) maxLvl = lvl;
  }

  return {
    route_id: routeId,
    route_name: routeName,
    total_distance_miles: Number(totalMiles.toFixed(2)),
    estimated_duration_seconds: durSec,
    estimated_duration_minutes: Number((durSec / 60).toFixed(1)),
    checkpoint_count: cps.length,
    low_risk_checkpoints: counts.Low,
    moderate_risk_checkpoints: counts.Moderate,
    high_risk_checkpoints: counts.High,
    severe_risk_checkpoints: counts.Severe,
    no_travel_checkpoints: counts['No Travel'],
    unavailable_checkpoints: 0,
    severe_risk_miles: Number(severeMiles.toFixed(2)),
    high_risk_miles: Number(highMiles.toFixed(2)),
    no_travel_miles: Number(noTravelMiles.toFixed(2)),
    covered_miles: Number(totalMiles.toFixed(2)),
    unavailable_miles: 0,
    forecast_coverage_pct: 100.0,
    average_risk_score: Number((weightedSum / totalMiles).toFixed(3)),
    overall_route_risk: maxLvl,
    is_safe_for_travel: counts['No Travel'] === 0,
    has_incomplete_forecast: false,
    safety_warnings:
      counts['No Travel'] > 0
        ? [`Unsafe for travel: ${counts['No Travel']} checkpoint(s) (${noTravelMiles.toFixed(1)} mi) trigger No Travel conditions.`]
        : [],
  };
}

export function buildDemoTripPayload(formInput = {}) {
  const interval = Number(formInput.checkpoint_interval_miles || 25);
  const weight = Number(formInput.truck_weight_lbs || 42000);
  const depDate = formInput.departure_date || '2026-12-16';
  const depTime = formInput.departure_time || '08:00';
  const departureMs = Date.parse(`${depDate}T${depTime}:00Z`) || Date.UTC(2026, 11, 16, 8, 0, 0);

  const routeDefs = [
    {
      route_id: 'route-1',
      name: 'Route A (I-55 Direct)',
      preference: 'recommended',
      distance_miles: 297.4,
      duration_seconds: 16920,
      geometry: [
        [41.8781, -87.6298],
        [41.525, -88.0817],
        [41.12, -88.429],
        [40.4842, -88.9937],
        [40.153, -89.36],
        [39.7817, -89.6501],
        [39.152, -89.81],
        [38.627, -90.1994],
      ],
    },
    {
      route_id: 'route-2',
      name: 'Route B (I-57 / I-70 East Bypass)',
      preference: 'alternative',
      distance_miles: 326.8,
      duration_seconds: 18540,
      geometry: [
        [41.8781, -87.6298],
        [41.48, -87.68],
        [40.82, -87.98],
        [40.1164, -88.2434],
        [39.48, -88.37],
        [39.12, -88.54],
        [38.89, -89.42],
        [38.627, -90.1994],
      ],
    },
    {
      route_id: 'route-3',
      name: 'Route C (I-80 / US-24 West Corridor)',
      preference: 'alternative',
      distance_miles: 342.1,
      duration_seconds: 19980,
      geometry: [
        [41.8781, -87.6298],
        [41.58, -88.62],
        [41.33, -89.13],
        [40.6936, -89.589],
        [40.12, -90.18],
        [39.73, -90.23],
        [39.12, -90.31],
        [38.627, -90.1994],
      ],
    },
  ];

  const baseCheckpointsByRoute = routeDefs.map((rd, idx) =>
    interpolateLine(rd.geometry, rd.distance_miles, interval, departureMs, rd.duration_seconds, idx, weight)
  );

  const hourlySimulations = {};
  for (let offset = 0; offset <= 48; offset++) {
    const simRoutes = {};
    const summaries = [];

    routeDefs.forEach((rd, rIdx) => {
      const evaluatedCps = baseCheckpointsByRoute[rIdx].checkpoints.map((cp) => {
        const shiftedEta = new Date(Date.parse(cp.estimated_arrival_time) + offset * 3600 * 1000).toISOString();
        const wx = synthesizeWeatherForOffset(rIdx, cp.index, offset);
        const risk = evaluateDemoRisk(wx.wind, wx.rain, wx.snow, weight);
        const { _routeSeed, ...cleanCp } = cp;
        return {
          ...cleanCp,
          estimated_arrival_time: shiftedEta,
          weather: {
            available: true,
            forecast_timestamp: shiftedEta,
            wind_speed_mph: wx.wind,
            rainfall_in_hr: wx.rain,
            snowfall_in_hr: wx.snow,
            temperature_f: wx.temp,
            weather_code: wx.snow > 0 ? 73 : wx.rain > 0.1 ? 63 : 2,
            reason: null,
          },
          risk,
        };
      });

      const summary = summarizeDemoRoute(rd.route_id, rd.name, rd.distance_miles, rd.duration_seconds, evaluatedCps);
      summaries.push(summary);
      simRoutes[rd.route_id] = { summary, checkpoints: evaluatedCps };
    });

    const safe = summaries.filter((s) => s.no_travel_checkpoints === 0);
    const unsafe = summaries.filter((s) => s.no_travel_checkpoints > 0);
    let recommendation;
    if (safe.length === 0) {
      recommendation = {
        recommended_route_id: null,
        recommended_route_name: null,
        no_safe_route: true,
        insufficient_forecast_data: false,
        explanation:
          'No route is currently suitable for travel. Every available route contains No Travel weather or truck-load restriction conditions.',
        ranked_route_ids: summaries.map((s) => s.route_id),
      };
    } else {
      safe.sort(
        (a, b) =>
          a.severe_risk_miles - b.severe_risk_miles ||
          a.high_risk_miles - b.high_risk_miles ||
          a.average_risk_score - b.average_risk_score ||
          a.estimated_duration_seconds - b.estimated_duration_seconds
      );
      const win = safe[0];
      recommendation = {
        recommended_route_id: win.route_id,
        recommended_route_name: win.route_name,
        no_safe_route: false,
        insufficient_forecast_data: false,
        explanation: `${win.route_name} is recommended as the safest available option with ${win.severe_risk_miles.toFixed(1)} severe-risk mi, ${win.high_risk_miles.toFixed(1)} high-risk mi, average risk score ${win.average_risk_score.toFixed(2)}/5, and ${(win.estimated_duration_minutes / 60).toFixed(1)} hr travel time.${
          unsafe.length > 0 ? ` Excluded unsafe No Travel route(s): ${unsafe.map((u) => u.route_name).join(', ')}.` : ''
        }`,
        ranked_route_ids: [...safe, ...unsafe].map((s) => s.route_id),
      };
    }

    hourlySimulations[String(offset)] = {
      offset_hours: offset,
      recommendation,
      routes: simRoutes,
    };
  }

  const baseline = hourlySimulations['0'];
  return {
    is_demo_data: true,
    trip: {
      origin: formInput.origin || 'Chicago, IL',
      destination: formInput.destination || 'St. Louis, MO',
      origin_resolved: { query: 'Chicago, IL', label: 'Chicago, IL, USA (DEMO DATA)', lat: 41.8781, lon: -87.6298 },
      destination_resolved: { query: 'St. Louis, MO', label: 'St. Louis, MO, USA (DEMO DATA)', lat: 38.627, lon: -90.1994 },
      departure_date: depDate,
      departure_time: depTime,
      departure_utc: new Date(departureMs).toISOString(),
      truck_weight_lbs: weight,
      checkpoint_interval_miles: interval,
    },
    routing_notice: 'DEMO DATA: Simulated 3-route corridor displayed because Django backend is offline in preview.',
    routes: routeDefs.map((rd) => ({
      route_id: rd.route_id,
      name: rd.name,
      profile: 'driving-hgv',
      preference: rd.preference,
      distance_miles: rd.distance_miles,
      duration_seconds: rd.duration_seconds,
      duration_minutes: Number((rd.duration_seconds / 60).toFixed(1)),
      geometry: rd.geometry,
      summary: baseline.routes[rd.route_id].summary,
      checkpoints: baseline.routes[rd.route_id].checkpoints,
    })),
    recommendation: baseline.recommendation,
    hourly_simulations: hourlySimulations,
  };
}
