import React from 'react';
import { getRiskStyle } from '../utils/riskFormatters';

export default function CorridorHeatmap({
  routes,
  selectedRouteId,
  selectedCheckpoint,
  onSelectCheckpoint,
  offsetHours,
}) {
  if (!routes || routes.length === 0) return null;

  return (
    <section id="heatmap" className="bg-white border border-slate-200 rounded-lg p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
        <div>
          <h3 className="font-display text-base font-semibold text-slate-900">
            Weather Corridor Risk Heatmap (+{offsetHours}h Departure)
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Proportional distance-weighted weather exposure along each route corridor. Click any segment to inspect that checkpoint.
          </p>
        </div>
      </div>

      <div className="space-y-4">
        {routes.map((route) => {
          const totalMiles = route.summary?.total_distance_miles || route.distance_miles || 1;
          const isSelectedRoute = route.route_id === selectedRouteId;

          return (
            <div key={route.route_id} className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className={`font-medium ${isSelectedRoute ? 'text-slate-900' : 'text-slate-600'}`}>
                  {route.name}
                </span>
                <span className="font-mono text-slate-500">
                  {route.summary?.overall_route_risk} · {totalMiles} mi
                </span>
              </div>

              <div className="flex w-full h-8 rounded-md overflow-hidden border border-slate-200 bg-slate-100">
                {(route.checkpoints || []).map((cp) => {
                  const pct = Math.max(1.5, (cp.segment_miles / totalMiles) * 100);
                  const level = cp.risk?.risk_level || 'Unavailable';
                  const st = getRiskStyle(level);
                  const isActiveCp =
                    isSelectedRoute && selectedCheckpoint?.index === cp.index;

                  return (
                    <button
                      key={cp.index}
                      type="button"
                      onClick={() => onSelectCheckpoint(route.route_id, cp.index)}
                      title={`${route.name} · Mile ${cp.distance_from_origin_miles} (${cp.segment_miles} mi weight) · ${level}`}
                      style={{ width: `${pct}%`, backgroundColor: st.color }}
                      className={`h-full border-r border-white/40 last:border-r-0 flex items-center justify-center text-[10px] font-mono font-semibold text-white transition-opacity cursor-pointer hover:opacity-90 ${
                        isActiveCp ? 'ring-2 ring-inset ring-slate-900' : ''
                      }`}
                    >
                      {pct >= 6 ? st.code : ''}
                    </button>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
