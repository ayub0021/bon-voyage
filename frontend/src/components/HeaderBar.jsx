import React from 'react';

export default function HeaderBar({ onFocusPlanner, onOpenHistory, savedCount }) {
  return (
    <header className="bg-white border-b border-slate-200 px-6 py-4">
      <div className="max-w-[1440px] mx-auto flex items-center justify-between gap-8">
        <a
          href="#planner"
          className="font-display text-lg font-bold tracking-tight text-slate-900 whitespace-nowrap shrink-0"
        >
          BON VOYAGE
        </a>

        <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-600">
          <a
            href="#planner"
            className="hover:text-slate-900 hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0"
          >
            Route Planner
          </a>
          <a
            href="#routes"
            className="hover:text-slate-900 hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0"
          >
            Route Comparison
          </a>
          <a
            href="#heatmap"
            className="hover:text-slate-900 hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0"
          >
            Corridor Heatmap
          </a>
          <button
            type="button"
            onClick={onOpenHistory}
            className="hover:text-slate-900 hover:underline underline-offset-4 transition-colors whitespace-nowrap shrink-0 cursor-pointer"
          >
            Saved Trips{savedCount > 0 ? ` (${savedCount})` : ''}
          </button>
        </nav>

        <div className="flex items-center shrink-0">
          <button
            type="button"
            onClick={onFocusPlanner}
            className="px-4 py-2 text-xs font-semibold text-white bg-slate-900 rounded-lg hover:bg-slate-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900 transition-colors whitespace-nowrap shrink-0 cursor-pointer"
          >
            New Route Analysis
          </button>
        </div>
      </div>
    </header>
  );
}
