import { create } from "zustand";
import { SEEDED_AGENTS, SEEDED_RUNS } from "../data/seedScenarios";
import type { AgentMessage, AgentProfile, RunRecord } from "../types/operations";

export type RunExecutionState = "idle" | "running" | "waiting_approval" | "completed";

interface MissionState {
  agents: AgentProfile[];
  runs: RunRecord[];
  activeRunId: string;
  runState: RunExecutionState;
  stepCursor: number;
  activeEdgeId: string | null;
  activeNodeId: string | null;
  visibleMessages: AgentMessage[];
  selectedNodeId: string | null;
  inspectorOpen: boolean;
  commandOpen: boolean;
  commandQuery: string;
  approvedRunIds: Record<string, boolean>;
  selectNode: (nodeId: string | null) => void;
  setInspectorOpen: (open: boolean) => void;
  setCommandOpen: (open: boolean) => void;
  setCommandQuery: (query: string) => void;
  scrubToStep: (index: number) => void;
  triggerScenario: (scenarioId?: string) => void;
  approveActiveRun: () => void;
  runCommandInput: (input: string) => string;
}

let activeTimer: number | null = null;

function clearRunTimer() {
  if (activeTimer !== null) {
    window.clearInterval(activeTimer);
    activeTimer = null;
  }
}

export const useMissionStore = create<MissionState>((set, get) => ({
  agents: SEEDED_AGENTS,
  runs: SEEDED_RUNS,
  activeRunId: SEEDED_RUNS[0].id,
  runState: "completed",
  stepCursor: SEEDED_RUNS[0].messages.length - 1,
  activeEdgeId: null,
  activeNodeId: null,
  visibleMessages: SEEDED_RUNS[0].messages,
  selectedNodeId: "twin",
  inspectorOpen: true,
  commandOpen: false,
  commandQuery: "",
  approvedRunIds: {},

  selectNode: (nodeId) =>
    set({
      selectedNodeId: nodeId,
      inspectorOpen: nodeId !== null,
    }),

  setInspectorOpen: (open) => set({ inspectorOpen: open }),
  setCommandOpen: (open) => set({ commandOpen: open }),
  setCommandQuery: (query) => set({ commandQuery: query }),

  scrubToStep: (index) => {
    clearRunTimer();
    const { runs, activeRunId, approvedRunIds } = get();
    const run = runs.find((r) => r.id === activeRunId) || runs[0];
    const clamped = Math.max(0, Math.min(index, run.messages.length - 1));
    const msg = run.messages[clamped];
    const isAtEnd = clamped === run.messages.length - 1;
    const needsApproval =
      isAtEnd &&
      run.authority.verdict === "REQUIRE_APPROVAL" &&
      !approvedRunIds[run.id];

    set({
      stepCursor: clamped,
      visibleMessages: run.messages.slice(0, clamped + 1),
      activeEdgeId: isAtEnd ? null : msg.edgeId,
      activeNodeId: msg.toNodeId,
      runState: isAtEnd ? (needsApproval ? "waiting_approval" : "completed") : "idle",
    });
  },

  triggerScenario: (scenarioId) => {
    clearRunTimer();
    const { runs } = get();
    const target =
      runs.find((r) => r.scenarioId === scenarioId || r.id === scenarioId) || runs[0];

    set({
      activeRunId: target.id,
      runState: "running",
      stepCursor: 0,
      visibleMessages: [target.messages[0]],
      activeEdgeId: target.messages[0].edgeId,
      activeNodeId: target.messages[0].toNodeId,
      selectedNodeId: target.messages[0].toNodeId,
      inspectorOpen: true,
    });

    let index = 1;
    activeTimer = window.setInterval(() => {
      const currentRun = get().runs.find((r) => r.id === target.id);
      if (!currentRun || index >= currentRun.messages.length) {
        clearRunTimer();
        const needsApproval =
          currentRun?.authority.verdict === "REQUIRE_APPROVAL" &&
          !get().approvedRunIds[target.id];
        set({
          runState: needsApproval ? "waiting_approval" : "completed",
          activeEdgeId: null,
          activeNodeId: needsApproval ? "approval" : "outcome",
          selectedNodeId: needsApproval ? "gate" : "twin",
        });
        return;
      }

      const msg = currentRun.messages[index];
      set((state) => ({
        stepCursor: index,
        visibleMessages: [...state.visibleMessages, msg],
        activeEdgeId: msg.edgeId,
        activeNodeId: msg.toNodeId,
      }));
      index += 1;
    }, 650);
  },

  approveActiveRun: () => {
    const { activeRunId } = get();
    set((state) => ({
      approvedRunIds: { ...state.approvedRunIds, [activeRunId]: true },
      runState: "completed",
      activeEdgeId: "e-app-out",
      activeNodeId: "outcome",
    }));
    window.setTimeout(() => {
      set({ activeEdgeId: null });
    }, 1200);
  },

  runCommandInput: (raw) => {
    const q = raw.trim().toLowerCase();
    if (!q) return "Enter a command or scenario name.";
    if (q.includes("ticket") || q.includes("complaint") || q.includes("support")) {
      get().triggerScenario("ticket-spike");
      set({ commandOpen: false });
      return "Triggered 3x Ticket Spike run (RUN-4522).";
    }
    if (q.includes("budget") || q.includes("cut") || q.includes("finance")) {
      if (q.includes("why") || q.includes("object")) {
        set({
          selectedNodeId: "finance",
          inspectorOpen: true,
          commandOpen: false,
        });
        return "Focused Finance agent objection in Inspector.";
      }
      get().triggerScenario("budget-cut");
      set({ commandOpen: false });
      return "Triggered 20% Budget Cut run (RUN-4523).";
    }
    if (q.includes("delay") || q.includes("supplier") || q.includes("run")) {
      get().triggerScenario("supplier-delay");
      set({ commandOpen: false });
      return "Triggered Supplier A delay 9d run (RUN-4521).";
    }
    set({ selectedNodeId: "orchestrator", inspectorOpen: true, commandOpen: false });
    return "Focused Orchestrator for directive inspection.";
  },
}));
