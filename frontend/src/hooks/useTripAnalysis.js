import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  analyzeTripRequest,
  checkHealth,
  getTripDetail,
  listSavedTrips,
} from '../services/api';
import { buildDemoTripPayload } from '../services/demoData';

export function useTripAnalysis() {
  const [analysis, setAnalysis] = useState(null);
  const [savedTrips, setSavedTrips] = useState([]);
  const [selectedRouteId, setSelectedRouteId] = useState(null);
  const [selectedCheckpoint, setSelectedCheckpoint] = useState(null);
  const [forecastOffsetHours, setForecastOffsetHours] = useState(0);
  const [showHeatmap, setShowHeatmap] = useState(true);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [backendStatus, setBackendStatus] = useState({ checked: false, online: false, orsConfigured: false });
  const [lastFormInput, setLastFormInput] = useState(null);

  const refreshHealthAndHistory = useCallback(async () => {
    try {
      const health = await checkHealth();
      setBackendStatus({
        checked: true,
        online: true,
        orsConfigured: Boolean(health?.openrouteservice_configured),
      });
      const history = await listSavedTrips();
      setSavedTrips(history?.trips || []);
    } catch {
      setBackendStatus({ checked: true, online: false, orsConfigured: false });
    }
  }, []);

  useEffect(() => {
    refreshHealthAndHistory();
  }, [refreshHealthAndHistory]);

  const applyLoadedAnalysis = useCallback((payload) => {
    setAnalysis(payload);
    setForecastOffsetHours(0);
    const recId = payload?.recommendation?.recommended_route_id;
    const firstId = payload?.routes?.[0]?.route_id || null;
    const activeId = recId || firstId;
    setSelectedRouteId(activeId);
    const activeRoute = payload?.routes?.find((r) => r.route_id === activeId) || payload?.routes?.[0];
    setSelectedCheckpoint(
      activeRoute?.checkpoints?.[0] ? { routeId: activeRoute.route_id, index: 0 } : null
    );
  }, []);

  const submitTrip = useCallback(
    async (formInput) => {
      setLoading(true);
      setError(null);
      setLastFormInput(formInput);
      try {
        const result = await analyzeTripRequest(formInput);
        applyLoadedAnalysis(result);
        refreshHealthAndHistory();
      } catch (err) {
        setError({
          message: err.message || 'Trip analysis failed.',
          code: err.code || 'error',
          details: err.details || null,
          backendUnavailable: Boolean(err.backendUnavailable),
        });
      } finally {
        setLoading(false);
      }
    },
    [applyLoadedAnalysis, refreshHealthAndHistory]
  );

  const loadSavedTrip = useCallback(
    async (tripId) => {
      setLoading(true);
      setError(null);
      try {
        const detail = await getTripDetail(tripId);
        applyLoadedAnalysis(detail.analysis_payload);
      } catch (err) {
        setError({
          message: err.message || 'Could not load saved trip.',
          code: err.code || 'error',
          backendUnavailable: Boolean(err.backendUnavailable),
        });
      } finally {
        setLoading(false);
      }
    },
    [applyLoadedAnalysis]
  );

  const loadExplicitDemoPreview = useCallback(
    (overrideInput = null) => {
      setError(null);
      const payload = buildDemoTripPayload(overrideInput || lastFormInput || {});
      applyLoadedAnalysis(payload);
    },
    [applyLoadedAnalysis, lastFormInput]
  );

  // Derive active snapshot for the 0-48h forecast slider from backend-evaluated simulations
  const activeState = useMemo(() => {
    if (!analysis) return null;
    const sim = analysis.hourly_simulations?.[String(forecastOffsetHours)];
    if (!sim) {
      return {
        routes: analysis.routes || [],
        recommendation: analysis.recommendation || null,
      };
    }

    const updatedRoutes = (analysis.routes || []).map((route) => {
      const simRoute = sim.routes?.[route.route_id];
      if (!simRoute) return route;
      return {
        ...route,
        summary: simRoute.summary,
        checkpoints: simRoute.checkpoints,
      };
    });

    return {
      routes: updatedRoutes,
      recommendation: sim.recommendation,
    };
  }, [analysis, forecastOffsetHours]);

  // Keep selectedRouteId valid if recommendation updates or when switching routes
  const activeRoute = useMemo(() => {
    if (!activeState?.routes?.length) return null;
    return (
      activeState.routes.find((r) => r.route_id === selectedRouteId) ||
      activeState.routes[0]
    );
  }, [activeState, selectedRouteId]);

  const activeCheckpoint = useMemo(() => {
    if (!activeRoute) return null;
    const idx =
      selectedCheckpoint && selectedCheckpoint.routeId === activeRoute.route_id
        ? selectedCheckpoint.index
        : 0;
    return activeRoute.checkpoints?.[idx] || activeRoute.checkpoints?.[0] || null;
  }, [activeRoute, selectedCheckpoint]);

  const handleSelectRoute = useCallback((routeId) => {
    setSelectedRouteId(routeId);
    setSelectedCheckpoint({ routeId, index: 0 });
  }, []);

  const handleSelectCheckpoint = useCallback((routeId, index) => {
    setSelectedRouteId(routeId);
    setSelectedCheckpoint({ routeId, index });
  }, []);

  return {
    analysis,
    activeState,
    activeRoute,
    activeCheckpoint,
    savedTrips,
    selectedRouteId: activeRoute?.route_id || null,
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
  };
}
