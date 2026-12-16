import React from 'react';
import { X } from 'lucide-react';

export default function TripHistoryModal({ isOpen, onClose, trips, onSelectTrip }) {
  if (!isOpen) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Saved Trip Analyses"
      className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4"
    >
      <div className="bg-white border border-slate-200 rounded-lg w-full max-w-2xl max-h-[80vh] flex flex-col overflow-hidden shadow-lg">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h2 className="font-display text-base font-semibold text-slate-900">
              Saved Trip Analyses
            </h2>
            <p className="text-xs text-slate-500">
              Reload previously evaluated routes persisted in SQLite.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close saved trips"
            className="p-1.5 rounded-md text-slate-500 hover:text-slate-900 hover:bg-slate-100 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="overflow-y-auto divide-y divide-slate-100">
          {!trips || trips.length === 0 ? (
            <div className="p-8 text-center text-sm text-slate-500">
              No saved trips found in the Django database yet. Submit a route analysis to persist it.
            </div>
          ) : (
            trips.map((trip) => (
              <button
                key={trip.id}
                type="button"
                onClick={() => {
                  onSelectTrip(trip.id);
                  onClose();
                }}
                className="w-full text-left px-5 py-3.5 hover:bg-slate-50 transition-colors flex items-center justify-between gap-4 cursor-pointer"
              >
                <div className="min-w-0">
                  <div className="text-sm font-medium text-slate-900 truncate">
                    {trip.origin} → {trip.destination}
                  </div>
                  <div className="text-xs text-slate-500 font-mono mt-0.5">
                    {trip.departure_date} {trip.departure_time} · {Number(trip.truck_weight_lbs).toLocaleString()} lb · {trip.checkpoint_interval_miles} mi interval
                  </div>
                </div>
                <span
                  className={`text-xs font-semibold px-2 py-0.5 rounded border whitespace-nowrap shrink-0 ${
                    trip.no_safe_route
                      ? 'text-red-800 bg-red-50 border-red-200'
                      : 'text-emerald-800 bg-emerald-50 border-emerald-200'
                  }`}
                >
                  {trip.no_safe_route ? 'No Safe Route' : 'Analyzed'}
                </span>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
