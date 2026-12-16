import React from 'react';
import { ChevronLeft, ChevronRight, RotateCcw } from 'lucide-react';
import { formatUtcTimestamp } from '../utils/riskFormatters';

export default function ForecastSlider({
  departureUtc,
  offsetHours,
  onChangeOffset,
}) {
  const shiftedDepartureIso = React.useMemo(() => {
    if (!departureUtc) return null;
    const ms = Date.parse(departureUtc);
    if (Number.isNaN(ms)) return null;
    return new Date(ms + offsetHours * 3600 * 1000).toISOString();
  }, [departureUtc, offsetHours]);

  return (
    <div className="bg-white border border-slate-200 rounded-lg p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="font-display text-sm font-semibold text-slate-900">
            Departure Forecast Window (0–48 Hours)
          </h3>
          <p className="text-xs text-slate-500">
            Slide to shift departure time and recompute checkpoint arrival weather, corridor risk, and route recommendation.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="text-right mr-2">
            <div className="font-mono text-sm font-semibold text-slate-900">
              +{offsetHours}h offset
            </div>
            {shiftedDepartureIso && (
              <div className="font-mono text-[11px] text-slate-500">
                Depart: {formatUtcTimestamp(shiftedDepartureIso)}
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={() => onChangeOffset(Math.max(0, offsetHours - 1))}
            disabled={offsetHours <= 0}
            aria-label="Step back 1 hour"
            className="p-2 border border-slate-300 rounded-md text-slate-700 hover:bg-slate-50 disabled:opacity-40 cursor-pointer"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => onChangeOffset(Math.min(48, offsetHours + 1))}
            disabled={offsetHours >= 48}
            aria-label="Step forward 1 hour"
            className="p-2 border border-slate-300 rounded-md text-slate-700 hover:bg-slate-50 disabled:opacity-40 cursor-pointer"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => onChangeOffset(0)}
            disabled={offsetHours === 0}
            className="px-2.5 py-2 border border-slate-300 rounded-md text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40 inline-flex items-center gap-1 cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Reset</span>
          </button>
        </div>
      </div>

      <div className="space-y-1.5">
        <input
          type="range"
          min={0}
          max={48}
          step={1}
          value={offsetHours}
          onChange={(e) => onChangeOffset(Number(e.target.value))}
          aria-label="Forecast departure offset in hours"
          className="w-full accent-slate-900 cursor-pointer"
        />
        <div className="flex justify-between text-[11px] font-mono text-slate-500">
          <span>+0h (Planned)</span>
          <span>+12h</span>
          <span>+24h</span>
          <span>+36h</span>
          <span>+48h</span>
        </div>
      </div>
    </div>
  );
}
