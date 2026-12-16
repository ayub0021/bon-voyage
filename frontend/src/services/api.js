const API_BASE = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');

export class ApiError extends Error {
  constructor(message, { status = 0, code = 'api_error', details = null, backendUnavailable = false } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
    this.backendUnavailable = backendUnavailable;
  }
}

async function requestJson(path, options = {}) {
  const url = `${API_BASE}${path}`;
  let response;
  try {
    response = await fetch(url, {
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
      ...options,
    });
  } catch (err) {
    throw new ApiError(
      'Unable to reach the Django backend API. Start the Django server (python manage.py runserver 8000) to run live routing and weather analyses.',
      { status: 0, code: 'backend_unreachable', backendUnavailable: true }
    );
  }

  const contentType = response.headers.get('content-type') || '';
  if (!contentType.includes('application/json')) {
    if (response.status === 404 || response.status >= 502) {
      throw new ApiError(
        'The Django backend API is not running behind /api. Start Django on port 8000 or set VITE_API_BASE_URL.',
        { status: response.status, code: 'backend_unreachable', backendUnavailable: true }
      );
    }
    throw new ApiError(`Unexpected response from server (HTTP ${response.status}).`, {
      status: response.status,
      code: 'invalid_response',
    });
  }

  const payload = await response.json();
  if (!response.ok) {
    const errObj = payload?.error || {};
    throw new ApiError(errObj.message || `Request failed with status ${response.status}.`, {
      status: response.status,
      code: errObj.code || 'api_error',
      details: errObj.details || null,
    });
  }

  return payload;
}

export function checkHealth() {
  return requestJson('/health/', { method: 'GET' });
}

export function analyzeTripRequest(tripInput) {
  return requestJson('/trips/analyze/', {
    method: 'POST',
    body: JSON.stringify(tripInput),
  });
}

export function listSavedTrips() {
  return requestJson('/trips/', { method: 'GET' });
}

export function getTripDetail(tripId, offsetHours = null) {
  const qs = offsetHours !== null ? `?offset_hours=${encodeURIComponent(offsetHours)}` : '';
  return requestJson(`/trips/${tripId}/${qs}`, { method: 'GET' });
}
