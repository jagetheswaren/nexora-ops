import { useState } from "react";
import { CheckCircle2, Download, FileCheck2, ShieldAlert, XCircle } from "lucide-react";
import { approveRun, downloadExecutiveBrief, getOrdersCsvUrl, rejectRun } from "../services/api";
import { useMissionStore } from "../stores/missionStore";

export function ApprovalsPage() {
  const { runs, activeRunId, selectRun, loadWorkspace } = useMissionStore();
  const [notes, setNotes] = useState("");
  const [decidedBy, setDecidedBy] = useState("ops.manager");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const waitingRuns = runs.filter((r) => r.status === "waiting_approval");
  const decidedRuns = runs.filter((r) => r.status !== "waiting_approval").slice(0, 12);
  const selected = runs.find((r) => r.id === activeRunId) || waitingRuns[0] || runs[0];

  const handleDecision = async (approved: boolean) => {
    if (!selected) return;
    setBusyId(selected.id);
    setFeedback(null);
    try {
      const res = approved
        ? await approveRun(selected.id, decidedBy, notes)
        : await rejectRun(selected.id, decidedBy, notes);
      setNotes("");
      await loadWorkspace(selected.id);
      setFeedback(`${res.run_id} -> ${res.status}: ${res.outcome_summary}`);
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Decision failed");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6 pb-24 max-w-6xl mx-auto space-y-4">
      <div>
        <h1 className="font-display text-xl font-semibold text-[var(--text)]">
          Approvals &amp; Authority Gate
        </h1>
        <p className="text-xs text-[var(--muted)] mt-0.5">
          Confirm or override escalated decisions; outcomes automatically feed the Earned Autonomy
          trust ledger
        </p>
      </div>

      {feedback && (
        <div className="surface-panel px-4 py-2.5 text-xs num text-[var(--accent)]">{feedback}</div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <section className="surface-panel overflow-hidden flex flex-col">
          <div className="px-4 py-2.5 border-b border-[var(--border)] flex items-center justify-between text-xs font-medium">
            <span>Awaiting Decision ({waitingRuns.length})</span>
            <ShieldAlert className="w-3.5 h-3.5 text-[var(--warning)]" />
          </div>
          <div className="divide-y divide-[var(--border)]">
            {waitingRuns.map((run) => (
              <button
                key={run.id}
                type="button"
                onClick={() => void selectRun(run.id)}
                className={`w-full text-left px-4 py-3 text-xs hover:bg-[var(--surface-2)] ${
                  selected?.id === run.id ? "bg-[var(--surface-2)]" : ""
                }`}
              >
                <div className="font-medium text-[var(--text)] truncate">{run.title}</div>
                <div className="num text-[11px] text-[var(--warning)] mt-0.5">
                  {run.id} · {run.status}
                </div>
              </button>
            ))}
            {waitingRuns.length === 0 && (
              <div className="px-4 py-4 text-xs text-[var(--muted)]">
                No runs waiting approval. Start a run from Canvas or Boardroom to test escalation.
              </div>
            )}
          </div>

          <div className="px-4 py-2 border-y border-[var(--border)] text-[11px] uppercase tracking-wider text-[var(--muted)] bg-[var(--surface-2)]/40">
            Recent Decisions ({decidedRuns.length})
          </div>
          <div className="divide-y divide-[var(--border)] max-h-64 overflow-y-auto">
            {decidedRuns.map((run) => (
              <button
                key={run.id}
                type="button"
                onClick={() => void selectRun(run.id)}
                className={`w-full text-left px-4 py-2.5 text-xs hover:bg-[var(--surface-2)] ${
                  selected?.id === run.id ? "bg-[var(--surface-2)]" : ""
                }`}
              >
                <div className="font-medium text-[var(--text)] truncate">{run.title}</div>
                <div className="num text-[11px] text-[var(--muted)] mt-0.5">
                  {run.id} · {run.status}
                </div>
              </button>
            ))}
          </div>
        </section>

        <section className="lg:col-span-2 surface-panel p-5 space-y-4">
          {selected ? (
            <>
              <div className="flex flex-wrap items-start justify-between gap-2 border-b border-[var(--border)] pb-3">
                <div>
                  <div className="num text-xs text-[var(--muted)]">{selected.id}</div>
                  <h2 className="font-display text-lg font-semibold text-[var(--text)]">
                    {selected.title}
                  </h2>
                  <p className="text-xs text-[var(--muted)] mt-1">{selected.incidentSummary}</p>
                </div>
                <div className="flex items-center gap-2">
                  <a
                    href={getOrdersCsvUrl()}
                    download="nexora_purchase_orders.csv"
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-[4px] border border-[var(--border)] text-xs text-[var(--text)] hover:bg-[var(--surface-2)]"
                  >
                    <Download className="w-3 h-3" />
                    PO CSV
                  </a>
                  <button
                    type="button"
                    onClick={() => void downloadExecutiveBrief(selected.id)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-[4px] border border-[var(--border)] text-xs text-[var(--text)] hover:bg-[var(--surface-2)]"
                  >
                    <Download className="w-3 h-3" />
                    Export Brief (.md)
                  </button>
                  <span className="num text-xs px-2 py-1 rounded-[4px] border border-[var(--border)]">
                    {selected.status}
                  </span>
                </div>
              </div>

              {selected.simulation && (
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                  <div className="p-3 rounded-[4px] bg-[var(--surface-2)]/50 border border-[var(--border)]">
                    <div className="text-[var(--muted)]">Proposed Cost</div>
                    <div className="num text-base font-semibold text-[var(--text)] mt-1">
                      ${selected.simulation.costUsd.toLocaleString()}
                    </div>
                  </div>
                  <div className="p-3 rounded-[4px] bg-[var(--surface-2)]/50 border border-[var(--border)]">
                    <div className="text-[var(--muted)]">Risk Reduction</div>
                    <div className="num text-base font-semibold text-[var(--success)] mt-1">
                      {selected.simulation.beforeRisk} → {selected.simulation.afterRisk}
                    </div>
                  </div>
                  <div className="p-3 rounded-[4px] bg-[var(--surface-2)]/50 border border-[var(--border)]">
                    <div className="text-[var(--muted)]">Stock Coverage</div>
                    <div className="num text-base font-semibold text-[var(--text)] mt-1">
                      {selected.simulation.daysOfStockBefore}d → {selected.simulation.daysOfStockAfter}d
                    </div>
                  </div>
                  <div className="p-3 rounded-[4px] bg-[var(--surface-2)]/50 border border-[var(--border)]">
                    <div className="text-[var(--muted)]">Stockout Prob.</div>
                    <div className="num text-base font-semibold text-[var(--text)] mt-1">
                      {selected.simulation.stockoutBeforePct}% → {selected.simulation.stockoutAfterPct}%
                    </div>
                  </div>
                </div>
              )}

              {selected.authority && (
                <div className="p-4 rounded-[4px] border border-[var(--border)] bg-[var(--bg)] space-y-2 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-[var(--text)] flex items-center gap-1.5">
                      <FileCheck2 className="w-3.5 h-3.5 text-[var(--accent)]" />
                      Authority Gate Verdict: {selected.authority.verdict}
                    </span>
                    <span className="num text-[var(--muted)]">
                      {selected.authority.actingAgentName} ({selected.authority.agentLevel}) · Limit $
                      {selected.authority.spendLimitUsd.toLocaleString()}
                    </span>
                  </div>
                  <p className="text-[var(--muted)]">{selected.authority.reason}</p>
                </div>
              )}

              {selected.status === "waiting_approval" ? (
                <div className="space-y-3 pt-2 border-t border-[var(--border)]">
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs">
                    <input
                      value={decidedBy}
                      onChange={(e) => setDecidedBy(e.target.value)}
                      placeholder="Reviewer ID"
                      className="bg-[var(--bg)] border border-[var(--border)] rounded-[4px] px-2.5 py-1.5 text-[var(--text)]"
                    />
                    <input
                      value={notes}
                      onChange={(e) => setNotes(e.target.value)}
                      placeholder="Decision rationale or audit note..."
                      className="sm:col-span-2 bg-[var(--bg)] border border-[var(--border)] rounded-[4px] px-2.5 py-1.5 text-[var(--text)]"
                    />
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      disabled={busyId === selected.id}
                      onClick={() => void handleDecision(true)}
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-[4px] bg-[var(--accent)] text-[#0B0B0C] font-semibold text-xs hover:opacity-90 disabled:opacity-50"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      Approve &amp; Execute
                    </button>
                    <button
                      type="button"
                      disabled={busyId === selected.id}
                      onClick={() => void handleDecision(false)}
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-[4px] border border-[var(--danger)]/50 text-[var(--danger)] font-semibold text-xs hover:bg-[var(--danger)]/10 disabled:opacity-50"
                    >
                      <XCircle className="w-3.5 h-3.5" />
                      Reject &amp; Halt
                    </button>
                  </div>
                </div>
              ) : (
                <div className="text-xs text-[var(--muted)] pt-2 border-t border-[var(--border)]">
                  Outcome: {selected.outcomeSummary || "Recorded."}
                </div>
              )}
            </>
          ) : (
            <div className="text-xs text-[var(--muted)]">Select a run to inspect its gate decision.</div>
          )}
        </section>
      </div>
    </div>
  );
}
