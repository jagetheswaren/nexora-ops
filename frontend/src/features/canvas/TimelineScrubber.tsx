import { useEffect, useState } from "react";
import { Pause, Play, SkipBack, SkipForward } from "lucide-react";
import { useMissionStore } from "../../stores/missionStore";

export function TimelineScrubber() {
  const { runs, activeRunId, stepCursor, scrubToStep } = useMissionStore();
  const [playing, setPlaying] = useState(false);
  const activeRun = runs.find((r) => r.id === activeRunId) || runs[0];
  const total = activeRun?.messages.length || 0;
  const currentMsg = total > 0 ? activeRun.messages[Math.min(stepCursor, total - 1)] : undefined;

  useEffect(() => {
    if (!playing || total <= 1) return;
    const id = window.setInterval(() => {
      if (stepCursor >= total - 1) {
        setPlaying(false);
        return;
      }
      scrubToStep(stepCursor + 1);
    }, 700);
    return () => window.clearInterval(id);
  }, [playing, stepCursor, total, scrubToStep]);

  return (
    <div className="fixed bottom-14 left-1/2 -translate-x-1/2 z-30 w-[calc(100vw-16px)] sm:w-[520px] surface-panel px-3 py-1.5 flex items-center gap-2.5 shadow-lg">
      <div className="flex items-center gap-1 shrink-0">
        <button
          type="button"
          disabled={total === 0 || stepCursor <= 0}
          onClick={() => {
            setPlaying(false);
            scrubToStep(stepCursor - 1);
          }}
          aria-label="Previous replay step"
          className="p-1 rounded-[4px] text-[var(--muted)] hover:text-[var(--text)] disabled:opacity-35"
        >
          <SkipBack className="w-3.5 h-3.5" />
        </button>
        <button
          type="button"
          disabled={total <= 1}
          onClick={() => {
            if (!playing && stepCursor >= total - 1) scrubToStep(0);
            setPlaying((p) => !p);
          }}
          aria-label={playing ? "Pause replay" : "Play run replay"}
          className="p-1 rounded-[4px] text-[var(--accent)] hover:bg-[var(--surface-2)] disabled:opacity-35"
        >
          {playing ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
        </button>
        <button
          type="button"
          disabled={total === 0 || stepCursor >= total - 1}
          onClick={() => {
            setPlaying(false);
            scrubToStep(stepCursor + 1);
          }}
          aria-label="Next replay step"
          className="p-1 rounded-[4px] text-[var(--muted)] hover:text-[var(--text)] disabled:opacity-35"
        >
          <SkipForward className="w-3.5 h-3.5" />
        </button>
      </div>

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
        onChange={(e) => {
          setPlaying(false);
          scrubToStep(Number(e.target.value));
        }}
        className="flex-1 h-1 accent-[var(--accent)] cursor-pointer disabled:opacity-40"
      />
      <span className="num text-xs text-[var(--text)] truncate max-w-[130px]">
        {currentMsg?.stageLabel || activeRun?.currentStage || "Idle"}
      </span>
    </div>
  );
}
