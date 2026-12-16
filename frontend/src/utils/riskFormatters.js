export const RISK_STYLES = {
  Low: {
    color: '#16a34a',
    fill: '#dcfce7',
    textClass: 'text-emerald-700',
    bgClass: 'bg-emerald-50',
    borderClass: 'border-emerald-200',
    barClass: 'bg-emerald-600',
    code: 'L',
    label: 'Low',
  },
  Moderate: {
    color: '#d97706',
    fill: '#fef3c7',
    textClass: 'text-amber-700',
    bgClass: 'bg-amber-50',
    borderClass: 'border-amber-200',
    barClass: 'bg-amber-500',
    code: 'M',
    label: 'Moderate',
  },
  High: {
    color: '#ea580c',
    fill: '#ffedd5',
    textClass: 'text-orange-700',
    bgClass: 'bg-orange-50',
    borderClass: 'border-orange-200',
    barClass: 'bg-orange-600',
    code: 'H',
    label: 'High',
  },
  Severe: {
    color: '#dc2626',
    fill: '#fee2e2',
    textClass: 'text-red-700',
    bgClass: 'bg-red-50',
    borderClass: 'border-red-200',
    barClass: 'bg-red-600',
    code: 'S',
    label: 'Severe',
  },
  'No Travel': {
    color: '#7f1d1d',
    fill: '#fecaca',
    textClass: 'text-red-900',
    bgClass: 'bg-red-100',
    borderClass: 'border-red-300',
    barClass: 'bg-red-900',
    code: 'NT',
    label: 'No Travel',
  },
  Unavailable: {
    color: '#64748b',
    fill: '#e2e8f0',
    textClass: 'text-slate-700',
    bgClass: 'bg-slate-100',
    borderClass: 'border-slate-300',
    barClass: 'bg-slate-400',
    code: '?',
    label: 'Unavailable',
  },
};

export const ROUTE_LINE_STYLES = [
  { dashArray: null, patternLabel: 'Solid line', strokeColor: '#0f172a' },
  { dashArray: '10 7', patternLabel: 'Dashed line', strokeColor: '#2563eb' },
  { dashArray: '3 6', patternLabel: 'Dotted line', strokeColor: '#475569' },
];

export function getRiskStyle(level) {
  return RISK_STYLES[level] || RISK_STYLES.Unavailable;
}

export function formatDurationMinutes(minutes) {
  if (minutes == null || Number.isNaN(minutes)) return '—';
  const totalMins = Math.round(minutes);
  const hrs = Math.floor(totalMins / 60);
  const mins = totalMins % 60;
  if (hrs === 0) return `${mins}m`;
  return `${hrs}h ${mins.toString().padStart(2, '0')}m`;
}

export function formatUtcTimestamp(isoString) {
  if (!isoString) return 'Unavailable';
  const d = new Date(isoString);
  if (Number.isNaN(d.getTime())) return isoString;
  return d.toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'UTC',
    hour12: false,
  }) + ' UTC';
}
