import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, Shield, TrendingUp } from "lucide-react";
import { fetchTrustEvents, promoteAgent } from "../services/api";
import { useMissionStore } from "../stores/missionStore";

export function RosterPage() {
  const { agents, loadWorkspace } = useMissionStore();
  const [promotingId, setPromotingId] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const { data: trustEvents = [], refetch: refetchEvents } = useQuery({
    queryKey: ["trust-events"],
    queryFn: fetchTrustEvents,
  });

  const handlePromote = async (agentId: string) => {
    setPromotingId(agentId);
    setNotice(null);
    try {
      await promoteAgent(agentId, "ops.manager");
      await Promise.all([loadWorkspace(), refetchEvents()]);
      setNotice(`Confirmed autonomy promotion for ${agentId}.`);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Promotion failed");
    } finally {
      setPromotingId(null);
    }
  };

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6 pb-24 max-w-6xl mx-auto space-y-4">
      <div>
        <h1 className="font-display text-xl font-semibold text-[var(--text)]">
          Earned Autonomy Roster
        </h1>
        <p className="text-xs text-[var(--muted)] mt-0.5">
          Probation thresholds (≥20 runs and ≥90% approval rate), spending limits, and trust
          transitions
        </p>
      </div>

      {notice && (
        <div className="surface-panel px-4 py-2.5 text-xs num text-[var(--accent)]">{notice}</div>
      )}

      <div className="surface-panel overflow-x-auto">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="border-b border-[var(--border)] text-[11px] uppercase tracking-wider text-[var(--muted)]">
              <th className="py-2.5 px-4">Agent</th>
              <th className="py-2.5 px-4">Level</th>
              <th className="py-2.5 px-4">Spend / Risk Cap</th>
              <th className="py-2.5 px-4">Trust Score</th>
              <th className="py-2.5 px-4">Runs / Approved</th>
              <th className="py-2.5 px-4 text-right">Governance</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[var(--border)]">
            {agents.map((agent) => {
              const eligible =
                agent.runsTotal >= 20 &&
                agent.approvalRate >= 90 &&
                agent.autonomyLevel !== "L4";

              return (
                <tr key={agent.id} className="hover:bg-[var(--surface-2)]/40">
                  <td className="py-3 px-4">
                    <div className="font-medium text-[var(--text)]">{agent.name}</div>
                    <div className="text-[11px] text-[var(--muted)]">{agent.summary}</div>
                  </td>
                  <td className="py-3 px-4 num">
                    <span className="px-2 py-0.5 rounded-[4px] border border-[var(--border)] bg-[var(--surface-2)] text-[var(--text)]">
                      {agent.autonomyLevel}
                    </span>
                    <div className="text-[11px] text-[var(--muted)] mt-1">{agent.autonomyLabel}</div>
                  </td>
                  <td className="py-3 px-4 num text-[var(--text)]">
                    ${agent.spendLimitUsd.toLocaleString()} · max risk {agent.riskLimit}
                  </td>
                  <td className="py-3 px-4 num text-[var(--text)]">{agent.trustScore.toFixed(1)}%</td>
                  <td className="py-3 px-4 num text-[var(--muted)]">
                    {agent.approvedRuns}/{agent.runsTotal} ({agent.approvalRate}%)
                  </td>
                  <td className="py-3 px-4 text-right">
                    {eligible ? (
                      <button
                        type="button"
                        disabled={promotingId === agent.id}
                        onClick={() => void handlePromote(agent.id)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-[4px] bg-[var(--accent)] text-[#0B0B0C] font-semibold text-[11px] hover:opacity-90 disabled:opacity-50"
                      >
                        <ArrowUpRight className="w-3 h-3" />
                        Confirm Promotion
                      </button>
                    ) : (
                      <span className="num text-[11px] text-[var(--muted)]">
                        {agent.runsTotal < 20 ? `${20 - agent.runsTotal} runs to eval` : "In policy"}
                      </span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <section className="surface-panel overflow-hidden">
        <div className="px-4 py-2.5 border-b border-[var(--border)] flex items-center gap-2 text-xs font-medium text-[var(--text)]">
          <TrendingUp className="w-3.5 h-3.5 text-[var(--accent)]" />
          Trust Events History ({trustEvents.length})
        </div>
        <div className="divide-y divide-[var(--border)]">
          {trustEvents.slice(0, 15).map((ev) => (
            <div key={ev.id} className="px-4 py-2.5 flex items-start justify-between gap-4 text-xs">
              <div className="space-y-0.5 min-w-0">
                <div className="flex items-center gap-2">
                  <Shield className="w-3.5 h-3.5 text-[var(--muted)]" />
                  <span className="font-medium text-[var(--text)]">{ev.agentId}</span>
                  <span className="num text-[11px] text-[var(--accent)]">{ev.eventType}</span>
                  <span className="num text-[11px] text-[var(--muted)]">
                    {ev.previousLevel} → {ev.newLevel}
                  </span>
                </div>
                <p className="text-[var(--muted)]">{ev.reason}</p>
              </div>
              <span className="num text-[11px] text-[var(--muted)] shrink-0">
                {ev.previousScore.toFixed(1)} → {ev.newScore.toFixed(1)}
              </span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
