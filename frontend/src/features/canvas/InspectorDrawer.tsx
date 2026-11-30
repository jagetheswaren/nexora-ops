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
  const isLive = runState === "running";

  return (
    <AnimatePresence>
      {inspectorOpen && (
        <motion.aside
          initial={{ x: 24, opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          exit={{ x: 24, opacity: 0 }}
          transition={{ duration: 0.2, ease: [0.2, 0.8, 0.2, 1] }}
          aria-label="Run and node inspector"
          className="absolute top-3 right-3 bottom-24 z-30 w-[calc(100vw-24px)] sm:w-88 surface-panel flex flex-col overflow-hidden shadow-xl"
        >
          <div className="px-4 py-3 border-b border-[var(--border)] flex items-center justify-between gap-2">
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className={`num text-xs ${isLive ? "text-[var(--accent)]" : "text-[var(--muted)]"}`}>
                  {activeRun.id}
                </span>
                <span className="num text-[11px] px-1.5 py-0.5 rounded-[4px] border border-[var(--border)] text-[var(--muted)]">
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

          <div className="px-4 py-3 border-b border-[var(--border)] grid grid-cols-2 gap-3 bg-[var(--surface-2)]/30">
            <div>
              <div className="text-xs text-[var(--muted)]">Estimated Cost</div>
              <div className="font-display text-2xl font-semibold text-[var(--text)] tracking-tight mt-0.5">
                <NumberTicker value={activeRun.simulation.costUsd} prefix="$" />
              </div>
              <div className="num text-xs text-[var(--muted)]">
                {activeRun.simulation.costDeltaPct > 0 ? "+" : ""}
                {activeRun.simulation.costDeltaPct.toFixed(1)}% delta
              </div>
            </div>
            <div>
              <div className="text-xs text-[var(--muted)]">Twin Risk Score</div>
              <div className="font-display text-2xl font-semibold text-[var(--text)] tracking-tight mt-0.5 flex items-baseline gap-1.5">
                <span className="num text-sm text-[var(--muted)] line-through">
                  {activeRun.simulation.beforeRisk}
                </span>
                <NumberTicker
                  value={activeRun.simulation.afterRisk}
                  className={isLive ? "text-[var(--accent)]" : "text-[var(--text)]"}
                />
              </div>
              <div className="num text-xs text-[var(--muted)]">
                {Math.round(activeRun.simulation.confidence * 100)}% confidence
              </div>
            </div>
          </div>

          {selectedAgent && (
            <div className="px-4 py-3 border-b border-[var(--border)] space-y-1.5 text-xs">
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
              <p className="text-[var(--muted)] pt-0.5">{selectedAgent.summary}</p>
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

          <div className="flex-1 overflow-y-auto px-4 py-3">
            <div className="text-[11px] font-medium uppercase tracking-wider text-[var(--muted)] pb-2 border-b border-[var(--border)]">
              Execution Timeline ({visibleMessages.length}/{activeRun.messages.length})
            </div>
            <div className="divide-y divide-[var(--border)]">
              {visibleMessages.map((msg) => (
                <div key={msg.id} className="py-2.5 flex items-start gap-3 text-xs">
                  <span className="num text-[var(--muted)] w-16 shrink-0">{msg.timestamp}</span>
                  <div className="min-w-0 space-y-0.5">
                    <div className="font-medium text-[var(--text)]">{msg.actorName}</div>
                    <p className="text-[var(--muted)] leading-snug">{msg.content}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </motion.aside>
      )}
    </AnimatePresence>
  );
}
