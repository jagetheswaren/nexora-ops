import { create } from "zustand";
import {
  approveRun,
  fetchAgents,
  fetchIncidents,
  fetchRunDetail,
  fetchRuns,
  mapApiRunRecord,
  openGlobalWebSocket,
  openRunWebSocket,
  rejectRun,
  startSupplierDelayRun,
  startTicketSpikeRun,
} from "../services/api";
import type { AgentMessage, AgentProfile, ApiIncident, RunRecord } from "../types/operations";

export type RunExecutionState =
  | "idle"
  | "queued"
  | "running"
  | "waiting_approval"
  | "completed"
  | "blocked"
  | "rejected"
  | "failed";

interface MissionState {
  dataSource: "loading" | "live" | "offline";
  wsConnected: boolean;
  errorMessage: string | null;
  agents: AgentProfile[];
  runs: RunRecord[];
  incidentsById: Record<string, ApiIncident>;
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
  actionPending: boolean;
  selectNode: (nodeId: string | null) => void;
  setInspectorOpen: (open: boolean) => void;
  setCommandOpen: (open: boolean) => void;
  setCommandQuery: (query: string) => void;
  scrubToStep: (index: number) => void;
  connectLiveFeed: () => () => void;
  loadWorkspace: (preferredRunId?: string) => Promise<void>;
  selectRun: (runId: string) => Promise<void>;
  triggerLiveSupplierDelay: () => Promise<void>;
  triggerLiveTicketSpike: () => Promise<void>;
  approveActiveRun: (notes?: string) => Promise<void>;
  rejectActiveRun: (notes?: string) => Promise<void>;
  runCommandInput: (input: string) => string;
}

let activeWs: WebSocket | null = null;
let pollTimer: number | null = null;

function stopLiveTracking() {
  if (activeWs) {
    activeWs.close();
    activeWs = null;
  }
  if (pollTimer !== null) {
    window.clearInterval(pollTimer);
    pollTimer = null;
  }
}

function mapStatusToRunState(status: string): RunExecutionState {
  switch (status) {
    case "queued":
    case "running":
    case "waiting_approval":
    case "completed":
    case "blocked":
    case "rejected":
    case "failed":
      return status;
    default:
      return "idle";
  }
}

export const useMissionStore = create<MissionState>((set, get) => ({
  dataSource: "loading",
  wsConnected: false,
  errorMessage: null,
  agents: [],
  runs: [],
  incidentsById: {},
  activeRunId: "",
  runState: "idle",
  stepCursor: 0,
  activeEdgeId: null,
  activeNodeId: null,
  visibleMessages: [],
  selectedNodeId: "twin",
  inspectorOpen: true,
  commandOpen: false,
  commandQuery: "",
  actionPending: false,

  selectNode: (nodeId) =>
    set({
      selectedNodeId: nodeId,
      inspectorOpen: nodeId !== null,
    }),

  setInspectorOpen: (open) => set({ inspectorOpen: open }),
  setCommandOpen: (open) => set({ commandOpen: open }),
  setCommandQuery: (query) => set({ commandQuery: query }),

  scrubToStep: (index) => {
    const { runs, activeRunId } = get();
    const run = runs.find((r) => r.id === activeRunId) || runs[0];
    if (!run || run.messages.length === 0) return;

    const clamped = Math.max(0, Math.min(index, run.messages.length - 1));
    const msg = run.messages[clamped];
    const isAtEnd = clamped === run.messages.length - 1;

    set({
      stepCursor: clamped,
      visibleMessages: run.messages.slice(0, clamped + 1),
      activeEdgeId: isAtEnd ? null : msg.edgeId,
      activeNodeId: msg.toNodeId,
      runState: isAtEnd ? mapStatusToRunState(run.status) : "idle",
    });
  },

  connectLiveFeed: () => {
    let closed = false;
    let reconnectTimer: number | null = null;
    let globalWs: WebSocket | null = null;

    const attach = () => {
      if (closed) return;
      globalWs = openGlobalWebSocket(
        (evt) => {
          const eventRunId = typeof evt.run_id === "string" ? evt.run_id : undefined;
          void get().loadWorkspace(eventRunId || get().activeRunId || undefined);
        },
        (connected) => set({ wsConnected: connected }),
      );
      globalWs.addEventListener("close", () => {
        if (!closed) {
          reconnectTimer = window.setTimeout(attach, 4000);
        }
      });
    };

    attach();
    return () => {
      closed = true;
      if (reconnectTimer !== null) window.clearTimeout(reconnectTimer);
      if (globalWs) globalWs.close();
    };
  },

  loadWorkspace: async (preferredRunId) => {
    try {
      const [agents, runSummaries, incidents] = await Promise.all([
        fetchAgents(),
        fetchRuns(),
        fetchIncidents(),
      ]);
      const incidentsById = Object.fromEntries(incidents.map((i) => [i.id, i]));
      const mappedRuns = runSummaries.map((s) =>
        mapApiRunRecord(s, incidentsById[s.incident_id], undefined, agents),
      );

      const currentId = preferredRunId || get().activeRunId || mappedRuns[0]?.id || "";
      set({
        dataSource: "live",
        errorMessage: null,
        agents,
        runs: mappedRuns,
        incidentsById,
        activeRunId: currentId,
      });

      if (currentId) {
        await get().selectRun(currentId);
      }
    } catch (err) {
      set({
        dataSource: "offline",
        errorMessage: err instanceof Error ? err.message : "Backend API unreachable",
      });
    }
  },

  selectRun: async (runId) => {
    stopLiveTracking();
    const syncDetail = async () => {
      const { agents, incidentsById, runs } = get();
      const detail = await fetchRunDetail(runId);
      const summary = runs.find((r) => r.id === runId);
      const incident = incidentsById[detail.incident_id];
      const fullRecord = mapApiRunRecord(detail, incident, detail, agents);
      const updatedRuns = summary
        ? runs.map((r) => (r.id === runId ? fullRecord : r))
        : [fullRecord, ...runs];

      const messages = fullRecord.messages;
      const lastMsg = messages[messages.length - 1];
      const nextState = mapStatusToRunState(fullRecord.status);
      const isActive = nextState === "queued" || nextState === "running";

      set({
        runs: updatedRuns,
        activeRunId: runId,
        runState: nextState,
        stepCursor: Math.max(messages.length - 1, 0),
        visibleMessages: messages,
        activeEdgeId: isActive && lastMsg ? lastMsg.edgeId : null,
        activeNodeId: lastMsg ? lastMsg.toNodeId : "intake",
      });

      return nextState;
    };

    try {
      const state = await syncDetail();
      if (state === "queued" || state === "running") {
        activeWs = openRunWebSocket(
          runId,
          () => {
            void syncDetail().then((latestState) => {
              if (latestState !== "queued" && latestState !== "running") {
                stopLiveTracking();
                set({ wsConnected: false });
              }
            });
          },
          (connected) => set({ wsConnected: connected }),
        );
        pollTimer = window.setInterval(() => {
          void syncDetail().then((latestState) => {
            if (latestState !== "queued" && latestState !== "running") {
              stopLiveTracking();
              set({ wsConnected: false });
              void get().loadWorkspace(runId);
            }
          });
        }, 1500);
      }
    } catch (err) {
      set({ errorMessage: err instanceof Error ? err.message : "Failed to load run details" });
    }
  },

  triggerLiveSupplierDelay: async () => {
    set({ actionPending: true, errorMessage: null, inspectorOpen: true });
    try {
      const started = await startSupplierDelayRun();
      await get().loadWorkspace(started.run_id);
      set({ actionPending: false });
    } catch (err) {
      set({
        actionPending: false,
        errorMessage: err instanceof Error ? err.message : "Failed to start supplier-delay run",
      });
    }
  },

  triggerLiveTicketSpike: async () => {
    set({ actionPending: true, errorMessage: null, inspectorOpen: true });
    try {
      const started = await startTicketSpikeRun();
      await get().loadWorkspace(started.run_id);
      set({ actionPending: false });
    } catch (err) {
      set({
        actionPending: false,
        errorMessage: err instanceof Error ? err.message : "Failed to start ticket-spike run",
      });
    }
  },

  approveActiveRun: async (notes = "") => {
    const { activeRunId } = get();
    if (!activeRunId) return;
    set({ actionPending: true, errorMessage: null });
    try {
      await approveRun(activeRunId, "ops.manager", notes);
      await get().loadWorkspace(activeRunId);
      set({ actionPending: false, activeNodeId: "outcome", selectedNodeId: "outcome" });
    } catch (err) {
      set({
        actionPending: false,
        errorMessage: err instanceof Error ? err.message : "Failed to approve run",
      });
    }
  },

  rejectActiveRun: async (notes = "") => {
    const { activeRunId } = get();
    if (!activeRunId) return;
    set({ actionPending: true, errorMessage: null });
    try {
      await rejectRun(activeRunId, "ops.manager", notes);
      await get().loadWorkspace(activeRunId);
      set({ actionPending: false, activeNodeId: "outcome", selectedNodeId: "outcome" });
    } catch (err) {
      set({
        actionPending: false,
        errorMessage: err instanceof Error ? err.message : "Failed to reject run",
      });
    }
  },

  runCommandInput: (raw) => {
    const q = raw.trim().toLowerCase();
    if (!q) return "Enter a command or scenario name.";
    if (q.includes("ticket") || q.includes("support") || q.includes("spike")) {
      void get().triggerLiveTicketSpike();
      set({ commandOpen: false });
      return "Started live ticket-spike run via API.";
    }
    if (q.includes("delay") || q.includes("supplier") || q.includes("run") || q.includes("start")) {
      void get().triggerLiveSupplierDelay();
      set({ commandOpen: false });
      return "Started live supplier-delay run via API.";
    }
    if (q.includes("finance") || q.includes("budget") || q.includes("object")) {
      set({ selectedNodeId: "finance", inspectorOpen: true, commandOpen: false });
      return "Focused Finance agent in Inspector.";
    }
    if (q.includes("critic") || q.includes("risk")) {
      set({ selectedNodeId: "critic", inspectorOpen: true, commandOpen: false });
      return "Focused Risk / Critic agent in Inspector.";
    }
    if (q.includes("twin")) {
      set({ selectedNodeId: "twin", inspectorOpen: true, commandOpen: false });
      return "Focused Digital Twin in Inspector.";
    }
    set({ selectedNodeId: "orchestrator", inspectorOpen: true, commandOpen: false });
    return "Focused Orchestrator for inspection.";
  },
}));
