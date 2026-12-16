import React, { useState } from 'react';
import { Navigation, Scale, Clock, Calendar } from 'lucide-react';

const INTERVAL_OPTIONS = [10, 25, 50];

function getDefaultDate() {
  const now = new Date();
  return now.toISOString().slice(0, 10);
}

export default function TripForm({ onSubmit, loading, originInputRef }) {
  const [origin, setOrigin] = useState('Chicago, IL');
  const [destination, setDestination] = useState('St. Louis, MO');
  const [departureDate, setDepartureDate] = useState(getDefaultDate);
  const [departureTime, setDepartureTime] = useState('08:00');
  const [truckWeight, setTruckWeight] = useState('42000');
  const [intervalMiles, setIntervalMiles] = useState(25);
  const [validationErrors, setValidationErrors] = useState({});

  const validate = () => {
    const errs = {};
    const o = origin.trim();
    const d = destination.trim();

    if (o.length < 2) {
      errs.origin = 'Enter a valid origin city, address, or postal code.';
    }
    if (d.length < 2) {
      errs.destination = 'Enter a valid destination city, address, or postal code.';
    }
    if (o.length >= 2 && d.length >= 2 && o.toLowerCase() === d.toLowerCase()) {
      errs.destination = 'Destination must be different from origin.';
    }
    if (!departureDate || !/^\d{4}-\d{2}-\d{2}$/.test(departureDate)) {
      errs.departureDate = 'Select a valid departure date.';
    }
    if (!departureTime || !/^\d{2}:\d{2}(:\d{2})?$/.test(departureTime)) {
      errs.departureTime = 'Select a valid departure time.';
    }

    const weightNum = Number(truckWeight);
    if (!truckWeight || Number.isNaN(weightNum) || weightNum <= 0 || weightNum > 200000) {
      errs.truckWeight = 'Enter a truck load weight between 1 and 200,000 lb.';
    }

    if (!INTERVAL_OPTIONS.includes(intervalMiles)) {
      errs.intervalMiles = 'Checkpoint interval must be 10, 25, or 50 miles.';
    }

    setValidationErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!validate()) return;
    onSubmit({
      origin: origin.trim(),
      destination: destination.trim(),
      departure_date: departureDate,
      departure_time: departureTime,
      truck_weight_lbs: Number(truckWeight),
      checkpoint_interval_miles: intervalMiles,
    });
  };

  return (
    <form
      onSubmit={handleSubmit}
      noValidate
      className="bg-white border border-slate-200 rounded-lg p-5 space-y-4"
    >
      <div className="border-b border-slate-100 pb-3">
        <h2 className="font-display text-base font-semibold text-slate-900">
          Dispatch Parameters
        </h2>
        <p className="text-xs text-slate-500 mt-0.5">
          Evaluate up to three routes against checkpoint arrival forecasts and load wind limits.
        </p>
      </div>

      <div className="space-y-3">
        <div>
          <label htmlFor="origin-input" className="block text-xs font-medium text-slate-700 mb-1">
            Origin Location
          </label>
          <div className="relative">
            <Navigation className="w-4 h-4 text-slate-400 absolute left-3 top-2.5 pointer-events-none" />
            <input
              ref={originInputRef}
              id="origin-input"
              type="text"
              value={origin}
              onChange={(e) => setOrigin(e.target.value)}
              placeholder="e.g., Chicago, IL"
              className="w-full pl-9 pr-3 py-2 text-sm bg-white border border-slate-300 rounded-md text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-slate-900/15 focus:border-slate-900"
            />
          </div>
          {validationErrors.origin && (
            <p className="text-xs text-red-600 mt-1">{validationErrors.origin}</p>
          )}
        </div>

        <div>
          <label htmlFor="destination-input" className="block text-xs font-medium text-slate-700 mb-1">
            Destination Location
          </label>
          <div className="relative">
            <Navigation className="w-4 h-4 text-slate-400 absolute left-3 top-2.5 pointer-events-none" />
            <input
              id="destination-input"
              type="text"
              value={destination}
              onChange={(e) => setDestination(e.target.value)}
              placeholder="e.g., St. Louis, MO"
              className="w-full pl-9 pr-3 py-2 text-sm bg-white border border-slate-300 rounded-md text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-slate-900/15 focus:border-slate-900"
            />
          </div>
          {validationErrors.destination && (
            <p className="text-xs text-red-600 mt-1">{validationErrors.destination}</p>
          )}
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label htmlFor="date-input" className="block text-xs font-medium text-slate-700 mb-1">
              Departure Date
            </label>
            <div className="relative">
              <Calendar className="w-4 h-4 text-slate-400 absolute left-3 top-2.5 pointer-events-none" />
              <input
                id="date-input"
                type="date"
                value={departureDate}
                onChange={(e) => setDepartureDate(e.target.value)}
                className="w-full pl-9 pr-2 py-2 text-sm font-mono bg-white border border-slate-300 rounded-md text-slate-900 focus:outline-none focus:ring-2 focus:ring-slate-900/15 focus:border-slate-900"
              />
            </div>
            {validationErrors.departureDate && (
              <p className="text-xs text-red-600 mt-1">{validationErrors.departureDate}</p>
            )}
          </div>

          <div>
            <label htmlFor="time-input" className="block text-xs font-medium text-slate-700 mb-1">
              Departure Time (UTC)
            </label>
            <div className="relative">
              <Clock className="w-4 h-4 text-slate-400 absolute left-3 top-2.5 pointer-events-none" />
              <input
                id="time-input"
                type="time"
                value={departureTime}
                onChange={(e) => setDepartureTime(e.target.value)}
                className="w-full pl-9 pr-2 py-2 text-sm font-mono bg-white border border-slate-300 rounded-md text-slate-900 focus:outline-none focus:ring-2 focus:ring-slate-900/15 focus:border-slate-900"
              />
            </div>
            {validationErrors.departureTime && (
              <p className="text-xs text-red-600 mt-1">{validationErrors.departureTime}</p>
            )}
          </div>
        </div>

        <div>
          <label htmlFor="weight-input" className="block text-xs font-medium text-slate-700 mb-1">
            Truck Load Weight (lb)
          </label>
          <div className="relative">
            <Scale className="w-4 h-4 text-slate-400 absolute left-3 top-2.5 pointer-events-none" />
            <input
              id="weight-input"
              type="number"
              min="1"
              max="200000"
              step="500"
              value={truckWeight}
              onChange={(e) => setTruckWeight(e.target.value)}
              className="w-full pl-9 pr-12 py-2 text-sm font-mono bg-white border border-slate-300 rounded-md text-slate-900 focus:outline-none focus:ring-2 focus:ring-slate-900/15 focus:border-slate-900"
            />
            <span className="text-xs text-slate-500 font-mono absolute right-3 top-2.5 pointer-events-none">
              lb
            </span>
          </div>
          {validationErrors.truckWeight && (
            <p className="text-xs text-red-600 mt-1">{validationErrors.truckWeight}</p>
          )}
          <p className="text-[11px] text-slate-500 mt-1">
            Load thresholds: &gt;30,000 lb restricts 45+ mph wind; &gt;40,000 lb escalates 35–44 mph wind to Severe.
          </p>
        </div>

        <div>
          <span className="block text-xs font-medium text-slate-700 mb-1.5">
            Checkpoint Interval
          </span>
          <div className="grid grid-cols-3 gap-1.5 p-1 bg-slate-100 rounded-lg">
            {INTERVAL_OPTIONS.map((opt) => (
              <button
                key={opt}
                type="button"
                onClick={() => setIntervalMiles(opt)}
                className={`py-2 px-3 text-xs font-medium rounded-md transition-colors whitespace-nowrap shrink-0 cursor-pointer ${
                  intervalMiles === opt
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {opt} miles
              </button>
            ))}
          </div>
          {validationErrors.intervalMiles && (
            <p className="text-xs text-red-600 mt-1">{validationErrors.intervalMiles}</p>
          )}
        </div>
      </div>

      <button
        type="submit"
        disabled={loading}
        className="w-full py-2.5 px-4 text-sm font-semibold text-white bg-slate-900 rounded-lg hover:bg-slate-800 disabled:opacity-60 disabled:cursor-not-allowed transition-colors cursor-pointer"
      >
        {loading ? 'Analyzing Routes & Forecasts...' : 'Analyze Routes'}
      </button>
    </form>
  );
}
