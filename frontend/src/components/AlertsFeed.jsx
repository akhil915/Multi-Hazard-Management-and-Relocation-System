import React from 'react';
import { 
  AlertOctagon, 
  AlertTriangle, 
  Info, 
  Radio, 
  Clock, 
  MapPin, 
  ArrowRight 
} from 'lucide-react';

export default function AlertsFeed({ alerts = [], onSelectAlertLocation }) {
  if (!alerts || alerts.length === 0) {
    return (
      <div className="glass-panel p-4 rounded-xl text-center text-xs text-slate-400">
        No demo risk thresholds are currently triggered; this is not a live nationwide alert feed.
      </div>
    );
  }

  return (
    <div className="glass-panel p-4 rounded-2xl border border-white/10 shadow-xl space-y-3">
      <div className="flex items-center justify-between pb-2 border-b border-white/10">
        <div className="flex items-center gap-2">
          <div className="relative flex h-3 w-3">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-3 w-3 bg-red-500"></span>
          </div>
          <h3 className="text-xs font-bold uppercase tracking-wider text-white">
            Demo Multi-Hazard Signals ({alerts.length})
          </h3>
        </div>
        <span className="text-[10px] font-mono text-slate-400">
          Sample Data Only
        </span>
      </div>

      <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
        {alerts.map((alert) => {
          const isCritical = alert.severity === 'critical';

          return (
            <div
              key={alert.id}
              className={`p-3 rounded-xl border transition-all ${
                isCritical
                  ? 'bg-red-950/30 border-red-500/40 hover:border-red-500'
                  : 'bg-amber-950/25 border-amber-500/30 hover:border-amber-500'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-1.5">
                  {isCritical ? (
                    <AlertOctagon className="w-4 h-4 text-red-400 shrink-0" />
                  ) : (
                    <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
                  )}
                  <span className="text-xs font-bold text-white">{alert.title}</span>
                </div>

                <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-black/40 text-slate-300">
                  {alert.timestamp}
                </span>
              </div>

              <p className="text-[11px] text-slate-300 mt-1 leading-snug">
                {alert.message}
              </p>

              <div className="flex items-center justify-between mt-2 pt-1.5 border-t border-white/5 text-[10px] text-slate-400">
                <span className="flex items-center gap-1 text-slate-300">
                  <MapPin className="w-3 h-3 text-blue-400" />
                  {alert.region}
                </span>

                <button
                  onClick={() => onSelectAlertLocation && onSelectAlertLocation(alert.location_id)}
                  className="text-blue-400 hover:text-blue-300 font-semibold flex items-center gap-1 hover:underline"
                >
                  Locate Habitation <ArrowRight className="w-3 h-3" />
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
