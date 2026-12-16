import React from 'react';
import { formatUtcTimestamp, getRiskStyle } from '../utils/riskFormatters';

export default function CheckpointInspector({
  route,
  selectedCheckpoint,
  onSelectCheckpoint,
}) {
  if (!route) return null;

  const checkpoints = route.checkpoints || [];
  const activeCp = selectedCheckpoint || checkpoints[0];
  const risk = activeCp?.risk || {};
  const wx = activeCp?.weather || {};
  const riskStyle = getRiskStyle(risk.risk_level);

  return (
    <section className="bg-white border border-slate-200 rounded-lg overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-200 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="font-display text-base font-semibold text-slate-900">
            Checkpoint Telemetry — {route.name}
          </h3>
          <p className="text-xs text-slate-500 mt-0.5">
            Select any checkpoint on the map or in the log below to inspect arrival weather and load-adjusted risk rules.
          </p>
        </div>
        <span className="text-xs font-mono text-slate-600">
          {checkpoints.length} checkpoints · {route.distance_miles} total mi
        </span>
      </div>

      {activeCp && (
        <div className="p-5 border-b border-slate-200 bg-slate-50/70">
          <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
            <div>
              <div className="text-xs text-slate-500">
                Checkpoint #{activeCp.index + 1}
                {activeCp.is_origin ? ' · Origin' : activeCp.is_destination ? ' · Destination' : ''}
                {' · '}
                <span className="font-mono">
                  {activeCp.lat.toFixed(4)}, {activeCp.lon.toFixed(4)}
                </span>
              </div>
              <div className="font-display text-base font-semibold text-slate-900 mt-0.5 font-mono">
                Mile {activeCp.distance_from_origin_miles} · ETA {formatUtcTimestamp(activeCp.estimated_arrival_time)}
              </div>
            </div>

            <span
              className={`text-xs font-semibold px-2.5 py-1 rounded border ${riskStyle.textClass} ${riskStyle.bgClass} ${riskStyle.borderClass}`}
            >
              Risk Level: {risk.risk_level || 'Unavailable'}
            </span>
          </div>

          {wx.available ? (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div className="bg-white border border-slate-200 rounded-md p-3">
                <div className="text-xs text-slate-500">Wind Speed</div>
                <div className="font-mono text-base font-semibold text-slate-900 mt-1">
                  {wx.wind_speed_mph} mph
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Wind: {risk.component_risks?.wind} · Load: {risk.component_risks?.load_wind}
                </div>
              </div>

              <div className="bg-white border border-slate-200 rounded-md p-3">
                <div className="text-xs text-slate-500">Rainfall</div>
                <div className="font-mono text-base font-semibold text-slate-900 mt-1">
                  {wx.rainfall_in_hr} in/hr
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Rain Risk: {risk.component_risks?.rain}
                </div>
              </div>

              <div className="bg-white border border-slate-200 rounded-md p-3">
                <div className="text-xs text-slate-500">Snowfall</div>
                <div className="font-mono text-base font-semibold text-slate-900 mt-1">
                  {wx.snowfall_in_hr} in/hr
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Snow Risk: {risk.component_risks?.snow}
                </div>
              </div>

              <div className="bg-white border border-slate-200 rounded-md p-3">
                <div className="text-xs text-slate-500">Segment Weight</div>
                <div className="font-mono text-base font-semibold text-slate-900 mt-1">
                  {activeCp.segment_miles} mi
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Slot: {formatUtcTimestamp(wx.forecast_timestamp)}
                </div>
              </div>
            </div>
          ) : (
            <div className="rounded-md border border-slate-300 bg-white p-3 text-xs text-slate-700">
              <strong className="font-semibold">Forecast Data Unavailable:</strong>{' '}
              {wx.reason || 'Requested arrival time falls outside available Open-Meteo forecast range. Missing data is never treated as safe.'}
            </div>
          )}

          {risk.reasons?.length > 0 && (
            <ul className="mt-3 space-y-1 text-xs text-slate-700">
              {risk.reasons.map((reason, idx) => (
                <li key={idx}>• {reason}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      <div className="overflow-x-auto max-h-72 overflow-y-auto">
        <table className="w-full text-left border-collapse text-xs">
          <thead className="bg-slate-50 sticky top-0 border-b border-slate-200 text-slate-600">
            <tr>
              <th className="py-2.5 px-4 font-medium">Mile</th>
              <th className="py-2.5 px-4 font-medium">Segment</th>
              <th className="py-2.5 px-4 font-medium">Arrival (UTC)</th>
              <th className="py-2.5 px-4 font-medium text-right">Wind</th>
              <th className="py-2.5 px-4 font-medium text-right">Rain</th>
              <th className="py-2.5 px-4 font-medium text-right">Snow</th>
              <th className="py-2.5 px-4 font-medium">Risk</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {checkpoints.map((cp) => {
              const cpStyle = getRiskStyle(cp.risk?.risk_level);
              const isActive = activeCp && cp.index === activeCp.index;
              const cpWx = cp.weather || {};
              return (
                <tr
                  key={cp.index}
                  onClick={() => onSelectCheckpoint(route.route_id, cp.index)}
                  className={`cursor-pointer transition-colors ${
                    isActive ? 'bg-slate-100' : 'hover:bg-slate-50'
                  }`}
                >
                  <td className="py-2.5 px-4 font-mono font-medium text-slate-900">
                    {cp.distance_from_origin_miles} mi
                  </td>
                  <td className="py-2.5 px-4 font-mono text-slate-600">
                    {cp.segment_miles} mi
                  </td>
                  <td className="py-2.5 px-4 font-mono text-slate-700 whitespace-nowrap">
                    {formatUtcTimestamp(cp.estimated_arrival_time)}
                  </td>
                  <td className="py-2.5 px-4 font-mono text-right text-slate-800">
                    {cpWx.available ? `${cpWx.wind_speed_mph} mph` : '—'}
                  </td>
                  <td className="py-2.5 px-4 font-mono text-right text-slate-800">
                    {cpWx.available ? `${cpWx.rainfall_in_hr} in/h` : '—'}
                  </td>
                  <td className="py-2.5 px-4 font-mono text-right text-slate-800">
                    {cpWx.available ? `${cpWx.snowfall_in_hr} in/h` : '—'}
                  </td>
                  <td className="py-2.5 px-4">
                    <span
                      className={`inline-block text-[11px] font-semibold px-2 py-0.5 rounded border whitespace-nowrap ${cpStyle.textClass} ${cpStyle.bgClass} ${cpStyle.borderClass}`}
                    >
                      {cp.risk?.risk_level || 'Unavailable'}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
