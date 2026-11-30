import { AnimatePresence, motion } from "motion/react";
import { CheckCircle2, ShieldAlert, X } from "lucide-react";
import { NumberTicker } from "../../components/common/NumberTicker";
import { useMissionStore } from "../../stores/missionStore";

export function InspectorDrawer() {
  const {
    agents,
    runs,
    activeRunId,
    runState,
    visibleMessages,
    selectedNodeId,
    inspectorOpen,
    approvedRunIds,
    setInspectorOpen,
    approveActiveRun,
  } = useMissionStore();

  const activeRun = runs.find((r) => r.id === activeRunId) || runs[0];
  const selectedAgent = agents.find((a) => a.id === selectedNodeId);
  const isApproved = Boolean(approvedRunIds[activeRun.id]);
  const waitingApproval =
    activeRun.authority.verdict === "REQUIRE_APPROVAL" && !isApproved;

  return (
    <AnimatePresence>
      {inspectorOpen && (
        <motion.aside
          initial={{ x: 24, opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          exit={{ x: 24, opacity: 0 }}
          transition={{ duration: 0.2, ease: [0.2, 0.8, 0.2, 1] }}
          aria-label="Run and node inspector"
          className="absolute top-3 right-3 bottom-20 z-30 w-[calc(100vw-24px)] sm:w-88 surface-panel flex flex-col overflow-hidden shadow-xl"
        >
          <div className="px-4 py-3 border-b border-[var(--border)] flex items-center justify-between gap-2">
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="num text-xs text-[var(--accent)]">{activeRun.id}</span>
                <span className="num text-[10px] px-1.5 py-0.5 rounded-[4px] border border-[var(--border)] text-[var(--muted)]">
                  demo data
                </span>
              </div>
              <h2 className="font-display text-sm font-semibold text-[var(--text)] truncate mt-0.5">
                {selectedAgent ? `${selectedAgent.name} (${selectedAgent.autonomyLevel})` : activeRun.title}
              </h2>
            </div>
            <button
              type="button"
              onClick={() => setInspectorOpen(false)}
              aria-label="Close inspector"
              className="p-1 rounded-[4px] text-[var(--muted)] hover:text-[var(--text)] hover:bg-[var(--surface-2)]"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          <div className="px-4 py-3 border-b border-[var(--border)] grid grid-cols-2 gap-3 bg-[var(--surface-2)]/40">
            <div>
              <div className="text-[11px] text-[var(--muted)]">Estimated Cost</div>
              <div className="font-display text-2xl font-semibold text-[var(--text)] tracking-tight mt-0.5">
                <NumberTicker value={activeRun.simulation.costUsd} prefix="$" />
              </div>
              <div className="num text-[11px] text-[var(--muted)]">
                {activeRun.simulation.costDeltaPct > 0 ? "+" : ""}
                {activeRun.simulation.costDeltaPct.toFixed(1)}% delta
              </div>
            </div>
            <div>
              <div className="text-[11px] text-[var(--muted)]">Twin Risk Score</div>
              <div className="font-display text-2xl font-semibold text-[var(--text)] tracking-tight mt-0.5 flex items-baseline gap-1.5">
                <span className="num text-sm text-[var(--muted)] line-through">
                  {activeRun.simulation.beforeRisk}
                </span>
                <NumberTicker value={activeRun.simulation.afterRisk} className="text-[var(--accent)]" />
              </div>
              <div className="num text-[11px] text-[var(--success)]">
                {Math.round(activeRun.simulation.confidence * 100)}% confidence
              </div>
            </div>
          </div>

          {selectedAgent && (
            <div className="px-4 py-3 border-b border-[var(--border)] space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-[var(--muted)]">Autonomy Level</span>
                <span className="num font-medium text-[var(--text)]">
                  {selectedAgent.autonomyLevel} · {selectedAgent.autonomyLabel}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[var(--muted)]">Spend Limit / Trust</span>
                <span className="num text-[var(--text)]">
                  ${selectedAgent.spendLimitUsd.toLocaleString()} · {selectedAgent.trustScore.toFixed(1)}%
                </span>
              </div>
              <p className="text-[var(--muted)]">{selectedAgent.summary}</p>
            </div>
          )}

          <div className="px-4 py-3 border-b border-[var(--border)] space-y-2 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-[var(--muted)]">Authority Gate</span>
              {waitingApproval ? (
                <span className="inline-flex items-center gap-1 num text-[var(--warning)]">
                  <ShieldAlert className="w-3.5 h-3.5" />
                  ESCALATED
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 num text-[var(--success)]">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  {isApproved ? "APPROVED" : "AUTO_EXECUTE"}
                </span>
              )}
            </div>
            <p className="text-[var(--muted)]">{activeRun.authority.reason}</p>
            {waitingApproval && runState !== "running" && (
              <button
                type="button"
                onClick={approveActiveRun}
                className="w-full py-1.5 px-3 rounded-[4px] bg-[var(--accent)] text-[#0B0B0C] font-semibold text-xs hover:opacity-90"
              >
                Approve &amp; Update Trust Score
              </button>
            )}
          </div>

          <div className="flex-1 overflow-y-auto px-4 py-3 space-y-2.5">
            <div className="text-[11px] font-medium uppercase tracking-wider text-[var(--muted)]">
              Execution Trace ({visibleMessages.length}/{activeRun.messages.length})
            </div>
            {visibleMessages.map((msg) => (
              <div
                key={msg.id}
                className="p-2.5 rounded-[4px] border border-[var(--border)] bg-[var(--surface-2)]/50 space-y-1 text-xs"
              >
                <div className="flex items-center justify-between">
                  <span className="font-medium text-[var(--text)]">{msg.actorName}</span>
                  <span className="num text-[10px] text-[var(--muted)]">{msg.timestamp}</span>
                </div>
                <p className="text-[var(--muted)] leading-snug">{msg.content}</p>
              </div>
            ))}
          </div>
        </motion.aside>
      )}
    </AnimatePresence>
  );
}
