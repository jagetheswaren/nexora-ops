import { useState } from "react";
import { Play, Radio, Sparkles, X } from "lucide-react";
import { useMissionStore } from "../../stores/missionStore";

export function IncidentFeed() {
  const {
    dataSource,
    runs,
    activeRunId,
    runState,
    actionPending,
    selectRun,
    triggerLiveSupplierDelay,
    triggerLiveTicketSpike,
  } = useMissionStore();
  const [mobileOpen, setMobileOpen] = useState(false);

  const visibleRuns = runs.slice(0, 6);

  const listContent = (
    <div className="surface-panel w-68 p-2.5 space-y-2 shadow-lg">
      <div className="flex items-center justify-between px-1">
        <div className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-[var(--muted)]">
          <Radio className="w-3 h-3 text-[var(--accent)]" />
          Incident Feed
        </div>
        <div className="flex items-center gap-1.5">
          <span className="num text-[10px] px-1.5 py-0.5 rounded-[4px] border border-[var(--border)] text-[var(--muted)]">
            {dataSource === "live" ? `${runs.length} runs` : dataSource}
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

      <div className="grid grid-cols-2 gap-1.5">
        <button
          type="button"
          disabled={actionPending || runState === "running" || runState === "queued"}
          onClick={() => {
            void triggerLiveSupplierDelay();
            setMobileOpen(false);
          }}
          className="flex items-center justify-between px-2 py-1.5 rounded-[4px] border border-[var(--accent)]/40 bg-[var(--accent-soft)] text-[11px] font-medium text-[var(--accent)] hover:opacity-90 disabled:opacity-50"
        >
          <span className="flex items-center gap-1 truncate">
            <Sparkles className="w-3 h-3 shrink-0" />
            Delay 9d
          </span>
          <Play className="w-2.5 h-2.5 fill-current shrink-0" />
        </button>
        <button
          type="button"
          disabled={actionPending || runState === "running" || runState === "queued"}
          onClick={() => {
            void triggerLiveTicketSpike();
            setMobileOpen(false);
          }}
          className="flex items-center justify-between px-2 py-1.5 rounded-[4px] border border-[var(--border-strong)] bg-[var(--surface-2)] text-[11px] font-medium text-[var(--text)] hover:border-[var(--accent)]/50 disabled:opacity-50"
        >
          <span className="truncate">3x Tickets</span>
          <Play className="w-2.5 h-2.5 fill-current shrink-0" />
        </button>
      </div>

      <div className="space-y-1 max-h-64 overflow-y-auto">
        {visibleRuns.map((run) => {
          const isCurrent = run.id === activeRunId;
          return (
            <button
              key={run.id}
              type="button"
              onClick={() => {
                void selectRun(run.id);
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
                <div className="num text-[11px] text-[var(--muted)] mt-0.5 truncate">
                  {run.id} · {run.status}
                </div>
              </div>
              <Play
                className={`w-3.5 h-3.5 shrink-0 mt-0.5 ${
                  isCurrent && (runState === "running" || runState === "queued")
                    ? "text-[var(--accent)]"
                    : "text-[var(--muted)]"
                }`}
              />
            </button>
          );
        })}
        {visibleRuns.length === 0 && (
          <div className="px-2 py-3 text-xs text-[var(--muted)]">
            {dataSource === "offline" ? "Backend API offline." : "No runs recorded yet."}
          </div>
        )}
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
