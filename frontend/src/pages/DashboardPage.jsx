import React, { useRef, useState } from 'react';
import { AlertCircle, MapPin } from 'lucide-react';
import CheckpointInspector from '../components/CheckpointInspector';
import CorridorHeatmap from '../components/CorridorHeatmap';
import ForecastSlider from '../components/ForecastSlider';
import HeaderBar from '../components/HeaderBar';
import MapView from '../components/MapView';
import RouteSummaryList from '../components/RouteSummaryList';
import TripForm from '../components/TripForm';
import TripHistoryModal from '../components/TripHistoryModal';
import { useTripAnalysis } from '../hooks/useTripAnalysis';

export default function DashboardPage() {
  const originInputRef = useRef(null);
  const [historyOpen, setHistoryOpen] = useState(false);

  const {
    analysis,
    activeState,
    activeRoute,
    activeCheckpoint,
    savedTrips,
    selectedRouteId,
    forecastOffsetHours,
    setForecastOffsetHours,
    showHeatmap,
    setShowHeatmap,
    loading,
    error,
    backendStatus,
    submitTrip,
    loadSavedTrip,
    loadExplicitDemoPreview,
    handleSelectRoute,
    handleSelectCheckpoint,
  } = useTripAnalysis();

  const handleFocusPlanner = () => {
    originInputRef.current?.focus();
    originInputRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  };

  const routes = activeState?.routes || [];
  const recommendation = activeState?.recommendation || null;

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900">
      <HeaderBar
        onFocusPlanner={handleFocusPlanner}
        onOpenHistory={() => setHistoryOpen(true)}
        savedCount={savedTrips.length}
      />

      <main className="flex-1 max-w-[1440px] w-full mx-auto px-4 sm:px-6 py-6 space-y-6">
        {analysis?.is_demo_data && (
          <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-950 flex flex-wrap items-center justify-between gap-3">
            <div>
              <strong className="font-semibold">DEMO DATA:</strong>{' '}
              Displaying simulated corridor preview because the Django backend is offline. Do not use demo data as live routing or weather intelligence.
            </div>
            <button
              type="button"
              onClick={handleFocusPlanner}
              className="font-semibold underline underline-offset-2 hover:text-amber-800 cursor-pointer"
            >
              Run Live Analysis
            </button>
          </div>
        )}

        {backendStatus.checked && backendStatus.online && !backendStatus.orsConfigured && (
          <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
            <strong className="font-semibold">Configuration Notice:</strong>{' '}
            The Django API is running, but <code className="font-mono">OPENROUTESERVICE_API_KEY</code> is not set in the server environment. Add your key in <code className="font-mono">.env</code> to fetch live routes.
          </div>
        )}

        <section id="planner" className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-4 space-y-4">
            <TripForm
              onSubmit={submitTrip}
              loading={loading}
              originInputRef={originInputRef}
            />

            {error && (
              <div
                role="alert"
                className="rounded-lg border border-red-200 bg-red-50 p-4 text-xs text-red-900 space-y-2.5"
              >
                <div className="flex items-start gap-2.5">
                  <AlertCircle className="w-4 h-4 text-red-700 shrink-0 mt-0.5" />
                  <div className="space-y-1">
                    <div className="font-semibold">Analysis Request Failed</div>
                    <p className="leading-relaxed">{error.message}</p>
                    {error.details && typeof error.details === 'object' && (
                      <ul className="list-disc pl-4 space-y-0.5 font-mono text-[11px]">
                        {Object.entries(error.details).map(([field, msgs]) => (
                          <li key={field}>
                            {field}: {Array.isArray(msgs) ? msgs.join(', ') : String(msgs)}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>

                {error.backendUnavailable && (
                  <div className="pt-2 border-t border-red-200 flex flex-wrap items-center justify-between gap-2">
                    <span className="text-[11px] text-red-800">
                      Previewing UI without Django server?
                    </span>
                    <button
                      type="button"
                      onClick={() => loadExplicitDemoPreview()}
                      className="px-3 py-1.5 text-xs font-semibold bg-white border border-red-300 text-red-900 rounded-md hover:bg-red-100 transition-colors cursor-pointer"
                    >
                      Load Demo Preview (DEMO DATA)
                    </button>
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="lg:col-span-8 space-y-4">
            {loading ? (
              <div className="bg-white border border-slate-200 rounded-lg h-[540px] flex flex-col items-center justify-center p-8 text-center">
                <div className="w-8 h-8 border-2 border-slate-300 border-t-slate-900 rounded-full animate-spin mb-3" />
                <p className="text-sm font-medium text-slate-900">
                  Generating Alternative Routes & Evaluating Arrival Weather
                </p>
                <p className="text-xs text-slate-500 mt-1 max-w-md">
                  Geocoding endpoints, requesting up to three driving corridors from OpenRouteService, and querying Open-Meteo hourly forecasts at each checkpoint ETA.
                </p>
              </div>
            ) : (
              <>
                <MapView
                  trip={analysis?.trip}
                  routes={routes}
                  recommendation={recommendation}
                  selectedRouteId={selectedRouteId}
                  selectedCheckpoint={activeCheckpoint}
                  showHeatmap={showHeatmap}
                  onToggleHeatmap={() => setShowHeatmap((v) => !v)}
                  onSelectRoute={handleSelectRoute}
                  onSelectCheckpoint={handleSelectCheckpoint}
                />

                {analysis && (
                  <ForecastSlider
                    departureUtc={analysis.trip?.departure_utc}
                    offsetHours={forecastOffsetHours}
                    onChangeOffset={setForecastOffsetHours}
                  />
                )}
              </>
            )}
          </div>
        </section>

        {!loading && !analysis && (
          <section className="bg-white border border-slate-200 rounded-lg p-8 text-center space-y-3">
            <div className="inline-flex items-center justify-center w-10 h-10 rounded-lg bg-slate-100 text-slate-700 mx-auto">
              <MapPin className="w-5 h-5" />
            </div>
            <h2 className="font-display text-base font-semibold text-slate-900">
              Ready for Weather-Aware Route Evaluation
            </h2>
            <p className="text-xs text-slate-600 max-w-xl mx-auto leading-relaxed">
              Submit an origin, destination, departure schedule, truck load weight, and checkpoint interval to compare up to three driving routes against wind, rain, snowfall, and load-specific restrictions.
            </p>
            {backendStatus.checked && !backendStatus.online && (
              <div className="pt-2">
                <button
                  type="button"
                  onClick={() => loadExplicitDemoPreview()}
                  className="px-4 py-2 text-xs font-semibold text-slate-900 bg-slate-100 border border-slate-300 rounded-lg hover:bg-slate-200 transition-colors cursor-pointer"
                >
                  Load Demo Preview (DEMO DATA)
                </button>
              </div>
            )}
          </section>
        )}

        {!loading && analysis && (
          <>
            <RouteSummaryList
              routes={routes}
              recommendation={recommendation}
              routingNotice={analysis.routing_notice}
              selectedRouteId={selectedRouteId}
              onSelectRoute={handleSelectRoute}
            />

            <CorridorHeatmap
              routes={routes}
              selectedRouteId={selectedRouteId}
              selectedCheckpoint={activeCheckpoint}
              onSelectCheckpoint={handleSelectCheckpoint}
              offsetHours={forecastOffsetHours}
            />

            <CheckpointInspector
              route={activeRoute}
              selectedCheckpoint={activeCheckpoint}
              onSelectCheckpoint={handleSelectCheckpoint}
            />
          </>
        )}
      </main>

      <footer className="border-t border-slate-200 bg-white px-6 py-4 mt-8">
        <div className="max-w-[1440px] mx-auto flex flex-wrap items-center justify-between gap-4 text-xs text-slate-500">
          <span>BON VOYAGE · Weather-Aware Commercial Truck Routing</span>
          <span>Routing: OpenRouteService · Weather: Open-Meteo · Map: OpenStreetMap</span>
        </div>
      </footer>

      <TripHistoryModal
        isOpen={historyOpen}
        onClose={() => setHistoryOpen(false)}
        trips={savedTrips}
        onSelectTrip={loadSavedTrip}
      />
    </div>
  );
}
