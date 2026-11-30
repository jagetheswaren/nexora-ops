import { useMissionStore } from "../../stores/missionStore";

export function TimelineScrubber() {
  const { runs, activeRunId, stepCursor, scrubToStep } = useMissionStore();
  const activeRun = runs.find((r) => r.id === activeRunId) || runs[0];
  const total = activeRun?.messages.length || 0;
  const currentMsg = total > 0 ? activeRun.messages[Math.min(stepCursor, total - 1)] : undefined;

  return (
    <div className="fixed bottom-14 left-1/2 -translate-x-1/2 z-30 w-[calc(100vw-16px)] sm:w-[460px] surface-panel px-3 py-1.5 flex items-center gap-3 shadow-lg">
      <span className="num text-xs text-[var(--muted)] shrink-0">
        {total > 0 ? `${stepCursor + 1}/${total}` : "0/0"}
      </span>
      <input
        type="range"
        min={0}
        max={Math.max(total - 1, 0)}
        value={Math.min(stepCursor, Math.max(total - 1, 0))}
        disabled={total === 0}
        aria-label="Run replay timeline scrubber"
        onChange={(e) => scrubToStep(Number(e.target.value))}
        className="flex-1 h-1 accent-[var(--accent)] cursor-pointer disabled:opacity-40"
      />
      <span className="num text-xs text-[var(--text)] truncate max-w-[140px]">
        {currentMsg?.stageLabel || activeRun?.currentStage || "Idle"}
      </span>
    </div>
  );
}
