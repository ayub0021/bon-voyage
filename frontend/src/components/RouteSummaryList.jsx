import React from 'react';
import { AlertTriangle, CheckCircle2, Info, ShieldAlert } from 'lucide-react';
import {
  ROUTE_LINE_STYLES,
  formatDurationMinutes,
  getRiskStyle,
} from '../utils/riskFormatters';

export default function RouteSummaryList({
  routes,
  recommendation,
  routingNotice,
  selectedRouteId,
  onSelectRoute,
}) {
  if (!routes || routes.length === 0) return null;

  const recId = recommendation?.recommended_route_id;
  const noSafeRoute = Boolean(recommendation?.no_safe_route);
  const insufficientData = Boolean(recommendation?.insufficient_forecast_data);

  return (
    <section id="routes" className="space-y-4">
      {recommendation && (
        <div
          className={`rounded-lg border p-4 ${
            noSafeRoute
              ? 'bg-red-50 border-red-200 text-red-950'
              : insufficientData
              ? 'bg-amber-50 border-amber-200 text-amber-950'
              : 'bg-emerald-50 border-emerald-200 text-emerald-950'
          }`}
        >
          <div className="flex items-start gap-3">
            {noSafeRoute ? (
              <ShieldAlert className="w-5 h-5 text-red-700 shrink-0 mt-0.5" />
            ) : insufficientData ? (
              <AlertTriangle className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
            ) : (
              <CheckCircle2 className="w-5 h-5 text-emerald-700 shrink-0 mt-0.5" />
            )}
            <div className="space-y-1">
              <h3 className="font-display text-sm font-semibold">
                {noSafeRoute
                  ? 'No Route Currently Suitable for Travel'
                  : insufficientData
                  ? 'Insufficient Weather Forecast Coverage'
                  : `Recommended Route: ${recommendation.recommended_route_name}`}
              </h3>
              <p className="text-xs leading-relaxed opacity-90">
                {recommendation.explanation}
              </p>
            </div>
          </div>
        </div>
      )}

      {routingNotice && (
        <div className="rounded-lg border border-slate-200 bg-slate-100 px-4 py-3 flex items-start gap-2.5 text-xs text-slate-700">
          <Info className="w-4 h-4 text-slate-500 shrink-0 mt-0.5" />
          <span>{routingNotice}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {routes.map((route, idx) => {
          const summary = route.summary || {};
          const lineStyle = ROUTE_LINE_STYLES[idx % ROUTE_LINE_STYLES.length];
          const riskStyle = getRiskStyle(summary.overall_route_risk);
          const isSelected = route.route_id === selectedRouteId;
          const isRecommended = route.route_id === recId;
          const isUnsafe = !summary.is_safe_for_travel && summary.no_travel_checkpoints > 0;

          return (
            <button
              key={route.route_id}
              type="button"
              onClick={() => onSelectRoute(route.route_id)}
              className={`text-left rounded-lg border p-4 transition-colors cursor-pointer ${
                isSelected
                  ? 'bg-white border-slate-900 ring-1 ring-slate-900'
                  : 'bg-white border-slate-200 hover:border-slate-300'
              }`}
            >
              <div className="flex items-start justify-between gap-2 pb-3 border-b border-slate-100">
                <div className="min-w-0">
                  <div className="flex items-center gap-2 text-xs text-slate-500 mb-1">
                    <span
                      className="inline-block w-6 h-0.5 shrink-0"
                      style={{
                        borderTopWidth: '2px',
                        borderTopStyle: lineStyle.dashArray
                          ? lineStyle.dashArray.startsWith('3')
                            ? 'dotted'
                            : 'dashed'
                          : 'solid',
                        borderTopColor: lineStyle.strokeColor,
                      }}
                    />
                    <span>{lineStyle.patternLabel}</span>
                    {isRecommended && (
                      <>
                        <span aria-hidden="true">·</span>
                        <span className="font-semibold text-emerald-700">Recommended</span>
                      </>
                    )}
                    {isUnsafe && (
                      <>
                        <span aria-hidden="true">·</span>
                        <span className="font-semibold text-red-700">Unsafe</span>
                      </>
                    )}
                  </div>
                  <h4 className="font-display text-sm font-semibold text-slate-900 truncate">
                    {route.name}
                  </h4>
                </div>

                <span
                  className={`text-xs font-semibold px-2 py-0.5 rounded border whitespace-nowrap shrink-0 ${riskStyle.textClass} ${riskStyle.bgClass} ${riskStyle.borderClass}`}
                >
                  {summary.overall_route_risk || 'Unavailable'}
                </span>
              </div>

              <dl className="grid grid-cols-2 gap-x-4 gap-y-2.5 pt-3 text-xs">
                <div>
                  <dt className="text-slate-500">Distance / Duration</dt>
                  <dd className="font-mono font-medium text-slate-900 mt-0.5">
                    {summary.total_distance_miles} mi · {formatDurationMinutes(summary.estimated_duration_minutes)}
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">Avg Risk Score</dt>
                  <dd className="font-mono font-medium text-slate-900 mt-0.5">
                    {summary.average_risk_score != null ? `${summary.average_risk_score.toFixed(2)} / 5` : 'Unavailable'}
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">Severe-Risk Miles</dt>
                  <dd className="font-mono font-medium text-slate-900 mt-0.5">
                    {summary.severe_risk_miles} mi
                  </dd>
                </div>
                <div>
                  <dt className="text-slate-500">High-Risk Miles</dt>
                  <dd className="font-mono font-medium text-slate-900 mt-0.5">
                    {summary.high_risk_miles} mi
                  </dd>
                </div>
              </dl>

              <div className="mt-3 pt-2.5 border-t border-slate-100 text-[11px] text-slate-600 flex flex-wrap items-center gap-x-2 gap-y-1 font-mono">
                <span>{summary.checkpoint_count} cps:</span>
                <span>L:{summary.low_risk_checkpoints}</span>
                <span>M:{summary.moderate_risk_checkpoints}</span>
                <span>H:{summary.high_risk_checkpoints}</span>
                <span>S:{summary.severe_risk_checkpoints}</span>
                <span className={summary.no_travel_checkpoints > 0 ? 'text-red-700 font-semibold' : ''}>
                  NT:{summary.no_travel_checkpoints}
                </span>
                {summary.unavailable_checkpoints > 0 && (
                  <span className="text-amber-700 font-semibold">
                    Unavail:{summary.unavailable_checkpoints}
                  </span>
                )}
              </div>

              {summary.safety_warnings?.length > 0 && (
                <p className="mt-2 text-[11px] text-red-700 leading-snug">
                  {summary.safety_warnings[0]}
                </p>
              )}
            </button>
          );
        })}
      </div>
    </section>
  );
}
