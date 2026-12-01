import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Cpu, Download, MessageSquare, ShieldAlert } from "lucide-react";
import { downloadExecutiveBrief, fetchLLMCalls } from "../services/api";
import { useMissionStore } from "../stores/missionStore";

const FILTER_TABS = [
  { id: "all", label: "All Steps" },
  { id: "debate", label: "Agent Debate" },
  { id: "decision", label: "Twin & Gate" },
] as const;

export function BoardroomPage() {
  const { runs, activeRunId, selectRun, triggerLiveSupplierDelay, actionPending } =
    useMissionStore();
  const [filter, setFilter] = useState<(typeof FILTER_TABS)[number]["id"]>("all");

  const activeRun = runs.find((r) => r.id === activeRunId) || runs[0];

  const { data: llmCalls = [] } = useQuery({
    queryKey: ["llm-calls", activeRun?.id],
    queryFn: () => fetchLLMCalls(50),
    refetchInterval: 5000,
  });

  const runCalls = llmCalls.filter((c) => !activeRun || c.runId === activeRun.id);
  const displayCalls = runCalls.length > 0 ? runCalls : llmCalls.slice(0, 10);

  const filteredMessages = (activeRun?.messages || []).filter((m) => {
    if (filter === "debate") {
      return ["plan", "proposal", "objection", "revision"].includes(m.type);
    }
    if (filter === "decision") {
      return ["simulation", "gate", "outcome"].includes(m.type);
    }
    return true;
  });

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6 pb-24 max-w-6xl mx-auto space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-xl font-semibold text-[var(--text)]">Boardroom</h1>
          <p className="text-xs text-[var(--muted)] mt-0.5">
            Multi-agent debate stream, disagreement spectrum, and live LLM call telemetry
          </p>
        </div>

        <div className="flex items-center gap-2">
          <select
            aria-label="Select run"
            value={activeRun?.id || ""}
            onChange={(e) => void selectRun(e.target.value)}
            className="bg-[var(--surface)] border border-[var(--border)] rounded-[4px] px-2.5 py-1.5 text-xs num text-[var(--text)] max-w-xs"
          >
            {runs.slice(0, 20).map((r) => (
              <option key={r.id} value={r.id}>
                {r.id} · {r.title} ({r.status})
              </option>
            ))}
          </select>

          {activeRun && (
            <button
              type="button"
              onClick={() => void downloadExecutiveBrief(activeRun.id)}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-[4px] border border-[var(--border)] text-xs text-[var(--text)] hover:bg-[var(--surface-2)]"
            >
              <Download className="w-3.5 h-3.5" />
              Export Brief
            </button>
          )}

          <button
            type="button"
            disabled={actionPending}
            onClick={() => void triggerLiveSupplierDelay()}
            className="px-3 py-1.5 text-xs font-semibold rounded-[4px] bg-[var(--accent)] text-[#0B0B0C] hover:opacity-90 disabled:opacity-50"
          >
            Run Live Debate
          </button>
        </div>
      </div>

      {activeRun && (
        <div className="surface-panel p-4 grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
          <div className="md:col-span-2">
            <div className="text-[11px] uppercase tracking-wider text-[var(--muted)]">
              Active Incident
            </div>
            <div className="font-medium text-[var(--text)] mt-0.5">{activeRun.title}</div>
            <p className="text-[var(--muted)] mt-0.5">{activeRun.incidentSummary}</p>
          </div>
          <div>
            <div className="text-[11px] uppercase tracking-wider text-[var(--muted)]">
              Run Status / Playbook
            </div>
            <div className="num text-[var(--text)] mt-1">
              {activeRun.status} · {activeRun.playbookId || "auto"}
            </div>
          </div>
          <div>
            <div className="text-[11px] uppercase tracking-wider text-[var(--muted)]">
              Authority Gate
            </div>
            <div className="num text-[var(--text)] mt-1">
              {activeRun.authority?.verdict || "Pending"}
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <section className="lg:col-span-2 surface-panel flex flex-col overflow-hidden">
          <div className="px-4 py-2.5 border-b border-[var(--border)] flex items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-medium text-[var(--text)]">
              <MessageSquare className="w-3.5 h-3.5 text-[var(--accent)]" />
              Debate Transcript ({filteredMessages.length})
            </div>
            <div className="flex items-center gap-1">
              {FILTER_TABS.map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setFilter(tab.id)}
                  className={`px-2 py-1 rounded-[4px] text-[11px] ${
                    filter === tab.id
                      ? "bg-[var(--surface-2)] text-[var(--accent)] border border-[var(--border-strong)]"
                      : "text-[var(--muted)] hover:text-[var(--text)]"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          <div className="divide-y divide-[var(--border)]">
            {filteredMessages.map((msg) => (
              <div key={msg.id} className="p-4 flex items-start gap-3 text-xs">
                <div className="w-24 shrink-0 space-y-1">
                  <div className="num text-[11px] text-[var(--muted)]">Step {msg.stepIndex}</div>
                  <span
                    className={`inline-block num text-[10px] px-1.5 py-0.5 rounded-[4px] border ${
                      msg.type === "objection"
                        ? "border-[var(--warning)]/60 text-[var(--warning)]"
                        : msg.type === "revision"
                          ? "border-[var(--accent)]/60 text-[var(--accent)]"
                          : "border-[var(--border)] text-[var(--muted)]"
                    }`}
                  >
                    {msg.type}
                  </span>
                </div>
                <div className="flex-1 min-w-0 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium text-[var(--text)]">
                      {msg.actorName} · {msg.stageLabel}
                    </span>
                    <span className="num text-[11px] text-[var(--muted)]">
                      {Math.round(msg.confidence * 100)}% conf · {msg.timestamp}
                    </span>
                  </div>
                  <p className="text-[var(--muted)] leading-relaxed">{msg.content}</p>
                </div>
              </div>
            ))}
            {filteredMessages.length === 0 && (
              <div className="p-6 text-xs text-[var(--muted)]">
                No debate messages recorded for this run filter yet.
              </div>
            )}
          </div>
        </section>

        <section className="surface-panel flex flex-col overflow-hidden">
          <div className="px-4 py-2.5 border-b border-[var(--border)] flex items-center gap-2 text-xs font-medium text-[var(--text)]">
            <Cpu className="w-3.5 h-3.5 text-[var(--accent)]" />
            Gateway LLM Calls ({displayCalls.length})
          </div>
          <div className="divide-y divide-[var(--border)]">
            {displayCalls.map((call) => (
              <div key={call.id} className="p-3 text-xs space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium text-[var(--text)]">{call.agentId}</span>
                  <span className="inline-flex items-center gap-1 num text-[11px]">
                    {call.status === "ok" ? (
                      <CheckCircle2 className="w-3 h-3 text-[var(--success)]" />
                    ) : (
                      <AlertTriangle className="w-3 h-3 text-[var(--warning)]" />
                    )}
                    {call.provider}
                  </span>
                </div>
                <div className="num text-[11px] text-[var(--muted)] truncate">{call.model}</div>
                <div className="num text-[11px] text-[var(--muted)] flex justify-between">
                  <span>
                    {call.inputTokens} in / {call.outputTokens} out
                  </span>
                  <span>
                    {call.latencyMs}ms · {call.costUsd === null ? "cost NULL" : `$${call.costUsd}`}
                  </span>
                </div>
              </div>
            ))}
            {displayCalls.length === 0 && (
              <div className="p-4 text-xs text-[var(--muted)] flex items-start gap-2">
                <ShieldAlert className="w-4 h-4 shrink-0 text-[var(--muted)]" />
                <span>No real LLM gateway calls stored yet. Add GEMINI_API_KEY or Ollama to execute live agent calls.</span>
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}
