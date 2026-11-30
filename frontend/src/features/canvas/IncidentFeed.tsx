import { useState } from "react";
import { Play, Radio, X } from "lucide-react";
import { useMissionStore } from "../../stores/missionStore";

export function IncidentFeed() {
  const { runs, activeRunId, runState, triggerScenario } = useMissionStore();
  const [mobileOpen, setMobileOpen] = useState(false);

  const listContent = (
    <div className="surface-panel w-64 p-2.5 space-y-2 shadow-lg">
      <div className="flex items-center justify-between px-1">
        <div className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-[var(--muted)]">
          <Radio className="w-3 h-3 text-[var(--accent)]" />
          Incident Feed
        </div>
        <div className="flex items-center gap-1.5">
          <span className="num text-[10px] px-1.5 py-0.5 rounded-[4px] border border-[var(--border)] text-[var(--muted)]">
            demo data
          </span>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            aria-label="Close incident feed"
            className="sm:hidden text-[var(--muted)] hover:text-[var(--text)]"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div className="space-y-1">
        {runs.map((run) => {
          const isCurrent = run.id === activeRunId;
          return (
            <button
              key={run.id}
              type="button"
              onClick={() => {
                triggerScenario(run.scenarioId);
                setMobileOpen(false);
              }}
              className={[
                "w-full text-left px-2.5 py-2 rounded-[4px] border transition-colors flex items-start justify-between gap-2",
                isCurrent
                  ? "bg-[var(--surface-2)] border-[var(--accent)]/60"
                  : "border-transparent hover:bg-[var(--surface-2)] hover:border-[var(--border)]",
              ].join(" ")}
            >
              <div className="min-w-0">
                <div className="text-xs font-medium text-[var(--text)] truncate">{run.title}</div>
                <div className="num text-[11px] text-[var(--muted)] mt-0.5">
                  {run.id} · {run.category}
                </div>
              </div>
              <Play
                className={`w-3.5 h-3.5 shrink-0 mt-0.5 ${
                  isCurrent && runState === "running"
                    ? "text-[var(--accent)]"
                    : "text-[var(--muted)]"
                }`}
              />
            </button>
          );
        })}
      </div>
    </div>
  );

  return (
    <>
      <div className="hidden sm:block absolute top-3 left-3 z-20">{listContent}</div>

      <div className="sm:hidden absolute top-3 left-3 z-20">
        {mobileOpen ? (
          listContent
        ) : (
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            className="surface-panel px-2.5 py-1.5 text-xs flex items-center gap-1.5 text-[var(--text)]"
          >
            <Radio className="w-3.5 h-3.5 text-[var(--accent)]" />
            <span>Incidents</span>
          </button>
        )}
      </div>
    </>
  );
}
