import React, { useEffect, useMemo } from 'react';
import L from 'leaflet';
import {
  CircleMarker,
  MapContainer,
  Marker,
  Polyline,
  Popup,
  TileLayer,
  Tooltip,
  useMap,
} from 'react-leaflet';
import {
  ROUTE_LINE_STYLES,
  formatDurationMinutes,
  formatUtcTimestamp,
  getRiskStyle,
} from '../utils/riskFormatters';

function createEndpointIcon(label, bgHex) {
  return L.divIcon({
    className: 'custom-endpoint-pin',
    html: `<div style="width:26px;height:26px;border-radius:9999px;background:${bgHex};color:#fff;font-family:'JetBrains Mono',monospace;font-size:12px;font-weight:700;display:flex;align-items:center;justify-content:center;border:2px solid #ffffff;box-shadow:0 2px 6px rgba(15,23,42,0.35);">${label}</div>`,
    iconSize: [26, 26],
    iconAnchor: [13, 13],
  });
}

const ORIGIN_ICON = createEndpointIcon('O', '#0f172a');
const DEST_ICON = createEndpointIcon('D', '#dc2626');

function FitBoundsOnTripChange({ routes, tripKey }) {
  const map = useMap();

  useEffect(() => {
    if (!routes || routes.length === 0) return;
    const allCoords = [];
    for (const r of routes) {
      for (const pt of r.geometry || []) {
        allCoords.push(pt);
      }
    }
    if (allCoords.length > 0) {
      const bounds = L.latLngBounds(allCoords);
      map.fitBounds(bounds, { padding: [36, 36] });
    }
  }, [map, tripKey]);

  return null;
}

function buildHeatmapSegments(route) {
  const geom = route?.geometry || [];
  const cps = route?.checkpoints || [];
  if (geom.length < 2 || cps.length === 0) return [];

  // Map each geometry vertex to nearest checkpoint along the route
  const segments = [];
  let currentColor = null;
  let currentLevel = null;
  let bucket = [];

  for (let i = 0; i < geom.length; i++) {
    const [lat, lon] = geom[i];
    let bestCp = cps[0];
    let bestDist = Infinity;
    for (const cp of cps) {
      const d = (cp.lat - lat) ** 2 + (cp.lon - lon) ** 2;
      if (d < bestDist) {
        bestDist = d;
        bestCp = cp;
      }
    }
    const level = bestCp.risk?.risk_level || 'Unavailable';
    const color = getRiskStyle(level).color;

    if (currentColor === null) {
      currentColor = color;
      currentLevel = level;
      bucket = [geom[i]];
    } else if (color === currentColor) {
      bucket.push(geom[i]);
    } else {
      bucket.push(geom[i]);
      if (bucket.length >= 2) {
        segments.push({ positions: bucket, color: currentColor, level: currentLevel });
      }
      currentColor = color;
      currentLevel = level;
      bucket = [geom[i]];
    }
  }
  if (bucket.length >= 2) {
    segments.push({ positions: bucket, color: currentColor, level: currentLevel });
  }
  return segments;
}

export default function MapView({
  trip,
  routes,
  recommendation,
  selectedRouteId,
  selectedCheckpoint,
  showHeatmap,
  onToggleHeatmap,
  onSelectRoute,
  onSelectCheckpoint,
}) {
  const originCoord = useMemo(() => {
    const o = trip?.origin_resolved;
    if (o?.lat != null && o?.lon != null) return [o.lat, o.lon];
    return routes?.[0]?.geometry?.[0] || [40.2, -89.0];
  }, [trip, routes]);

  const destCoord = useMemo(() => {
    const d = trip?.destination_resolved;
    if (d?.lat != null && d?.lon != null) return [d.lat, d.lon];
    const g = routes?.[0]?.geometry;
    return g?.length ? g[g.length - 1] : [38.6, -90.2];
  }, [trip, routes]);

  const activeRoute = useMemo(
    () => routes?.find((r) => r.route_id === selectedRouteId) || routes?.[0] || null,
    [routes, selectedRouteId]
  );

  const heatmapSegments = useMemo(
    () => (showHeatmap && activeRoute ? buildHeatmapSegments(activeRoute) : []),
    [showHeatmap, activeRoute]
  );

  const tripKey = `${trip?.origin}-${trip?.destination}-${trip?.departure_utc}-${routes?.length || 0}`;
  const recId = recommendation?.recommended_route_id;

  return (
    <div className="bg-white border border-slate-200 rounded-lg overflow-hidden">
      <div className="px-4 py-3 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="font-display text-sm font-semibold text-slate-900">
            Interactive Route & Weather Risk Map
          </h3>
          <p className="text-xs text-slate-500">
            {activeRoute
              ? `Viewing ${activeRoute.name} (${activeRoute.distance_miles} mi · ${formatDurationMinutes(activeRoute.duration_minutes)})`
              : 'Enter origin and destination to generate alternative truck routes.'}
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={onToggleHeatmap}
            className={`px-3 py-1.5 text-xs font-medium rounded-md border transition-colors whitespace-nowrap shrink-0 cursor-pointer ${
              showHeatmap
                ? 'bg-slate-900 text-white border-slate-900'
                : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
            }`}
          >
            {showHeatmap ? 'Corridor Heatmap: On' : 'Corridor Heatmap: Off'}
          </button>
        </div>
      </div>

      <div className="relative h-[480px] w-full">
        <MapContainer
          center={originCoord}
          zoom={6}
          className="h-full w-full z-0"
          scrollWheelZoom={true}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          <FitBoundsOnTripChange routes={routes} tripKey={tripKey} />

          {/* Weather Corridor Heatmap halo along the selected route */}
          {heatmapSegments.map((seg, idx) => (
            <Polyline
              key={`heat-${idx}`}
              positions={seg.positions}
              pathOptions={{
                color: seg.color,
                weight: 16,
                opacity: 0.42,
                lineCap: 'round',
                lineJoin: 'round',
              }}
            >
              <Tooltip sticky>Corridor Risk Band: {seg.level}</Tooltip>
            </Polyline>
          ))}

          {/* Alternative route polylines with distinct visual dash patterns */}
          {(routes || []).map((route, idx) => {
            const style = ROUTE_LINE_STYLES[idx % ROUTE_LINE_STYLES.length];
            const isSelected = route.route_id === activeRoute?.route_id;
            const isRecommended = route.route_id === recId;
            return (
              <Polyline
                key={route.route_id}
                positions={route.geometry}
                pathOptions={{
                  color: isRecommended ? '#0f172a' : style.strokeColor,
                  weight: isSelected ? 5 : 3.5,
                  opacity: isSelected ? 0.95 : 0.6,
                  dashArray: style.dashArray,
                }}
                eventHandlers={{
                  click: () => onSelectRoute(route.route_id),
                }}
              >
                <Tooltip sticky>
                  <div className="text-xs">
                    <div className="font-semibold">
                      {route.name} {isRecommended ? '(Recommended)' : ''}
                    </div>
                    <div>
                      {route.distance_miles} mi · {formatDurationMinutes(route.duration_minutes)} · Risk:{' '}
                      {route.summary?.overall_route_risk}
                    </div>
                  </div>
                </Tooltip>
              </Polyline>
            );
          })}

          {/* Checkpoints across routes (selected route highlighted, others smaller) */}
          {(routes || []).map((route) => {
            const isSelectedRoute = route.route_id === activeRoute?.route_id;
            return (route.checkpoints || []).map((cp) => {
              const level = cp.risk?.risk_level || 'Unavailable';
              const rStyle = getRiskStyle(level);
              const isSelectedCp =
                isSelectedRoute && selectedCheckpoint?.index === cp.index;
              const wx = cp.weather || {};

              return (
                <CircleMarker
                  key={`${route.route_id}-cp-${cp.index}`}
                  center={[cp.lat, cp.lon]}
                  radius={isSelectedCp ? 9 : isSelectedRoute ? 6.5 : 4}
                  pathOptions={{
                    color: isSelectedCp ? '#0f172a' : '#ffffff',
                    weight: isSelectedCp ? 2.5 : 1.5,
                    fillColor: rStyle.color,
                    fillOpacity: isSelectedRoute ? 0.95 : 0.65,
                  }}
                  eventHandlers={{
                    click: () => onSelectCheckpoint(route.route_id, cp.index),
                  }}
                >
                  <Popup>
                    <div className="text-xs space-y-1 min-w-[190px]">
                      <div className="font-semibold text-slate-900">
                        {route.name} · Mile {cp.distance_from_origin_miles}
                      </div>
                      <div className="text-slate-600 font-mono">
                        ETA: {formatUtcTimestamp(cp.estimated_arrival_time)}
                      </div>
                      <div>
                        Risk: <strong style={{ color: rStyle.color }}>{level}</strong>
                      </div>
                      {wx.available ? (
                        <div className="font-mono text-slate-700 pt-1 border-t border-slate-200">
                          <div>Wind: {wx.wind_speed_mph} mph</div>
                          <div>Rain: {wx.rainfall_in_hr} in/hr</div>
                          <div>Snow: {wx.snowfall_in_hr} in/hr</div>
                        </div>
                      ) : (
                        <div className="text-slate-500 italic pt-1 border-t border-slate-200">
                          Forecast unavailable
                        </div>
                      )}
                    </div>
                  </Popup>
                </CircleMarker>
              );
            });
          })}

          {routes?.length > 0 && (
            <>
              <Marker position={originCoord} icon={ORIGIN_ICON}>
                <Tooltip direction="top">Origin: {trip?.origin_resolved?.label || trip?.origin}</Tooltip>
              </Marker>
              <Marker position={destCoord} icon={DEST_ICON}>
                <Tooltip direction="top">
                  Destination: {trip?.destination_resolved?.label || trip?.destination}
                </Tooltip>
              </Marker>
            </>
          )}
        </MapContainer>
      </div>

      {/* Clean legend bar */}
      <div className="px-4 py-2.5 bg-slate-50 border-t border-slate-200 flex flex-wrap items-center justify-between gap-3 text-[11px] text-slate-600">
        <div className="flex flex-wrap items-center gap-4">
          {['Low', 'Moderate', 'High', 'Severe', 'No Travel', 'Unavailable'].map((lvl) => {
            const st = getRiskStyle(lvl);
            return (
              <span key={lvl} className="inline-flex items-center gap-1.5">
                <span
                  className="w-2.5 h-2.5 rounded-full inline-block border border-white shadow-xs"
                  style={{ backgroundColor: st.color }}
                />
                <span>{lvl}</span>
              </span>
            );
          })}
        </div>
        <div className="flex items-center gap-3 font-mono text-slate-500">
          <span>O: Origin</span>
          <span>D: Destination</span>
        </div>
      </div>
    </div>
  );
}
