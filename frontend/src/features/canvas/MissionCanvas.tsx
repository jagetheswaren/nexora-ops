import "@xyflow/react/dist/style.css";
import { useEffect, useMemo } from "react";
import {
  Background,
  BackgroundVariant,
  Controls,
  MarkerType,
  ReactFlow,
  useReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import { useMissionStore } from "../../stores/missionStore";
import { BeamEdge } from "./BeamEdge";
import { IncidentFeed } from "./IncidentFeed";
import { InspectorDrawer } from "./InspectorDrawer";
import { TimelineScrubber } from "./TimelineScrubber";
import { AgentNode, GateNode, StageNode, TwinNode } from "./nodes/CanvasNodes";

const nodeTypes = {
  agent: AgentNode,
  twin: TwinNode,
  gate: GateNode,
  stage: StageNode,
};

const edgeTypes = {
  beam: BeamEdge,
};

function CanvasFitter({ inspectorOpen }: { inspectorOpen: boolean }) {
  const { fitView } = useReactFlow();
  useEffect(() => {
    const id = window.setTimeout(() => {
      void fitView({ padding: 0.08, duration: 200 });
    }, 60);
    return () => window.clearTimeout(id);
  }, [inspectorOpen, fitView]);
  return null;
}

export function MissionCanvas() {
  const {
    agents,
    runs,
    activeRunId,
    runState,
    visibleMessages,
    activeEdgeId,
    activeNodeId,
    selectedNodeId,
    inspectorOpen,
    approvedRunIds,
    selectNode,
  } = useMissionStore();

  const activeRun = runs.find((r) => r.id === activeRunId) || runs[0];
  const isApproved = Boolean(approvedRunIds[activeRun.id]);
  const isLive = runState === "running";

  const { visitedNodeIds, visitedEdgeIds, completedNodeIds } = useMemo(() => {
    const vNodes = new Set<string>(["intake"]);
    const vEdges = new Set<string>();
    const cNodes = new Set<string>();

    for (const msg of visibleMessages) {
      vNodes.add(msg.fromNodeId);
      vNodes.add(msg.toNodeId);
      vEdges.add(msg.edgeId);
      cNodes.add(msg.fromNodeId);
    }
    if (runState === "completed" || isApproved) {
      cNodes.add("approval");
      cNodes.add("outcome");
      vNodes.add("outcome");
      vEdges.add("e-app-out");
    }
    return { visitedNodeIds: vNodes, visitedEdgeIds: vEdges, completedNodeIds: cNodes };
  }, [visibleMessages, runState, isApproved]);

  const nodes: Node[] = useMemo(() => {
    const byId = Object.fromEntries(agents.map((a) => [a.id, a]));
    const stateFlags = (id: string) => ({
      isActive: activeNodeId === id,
      isCompleted: completedNodeIds.has(id),
      isDimmed: !visitedNodeIds.has(id) && activeNodeId !== id,
      isSelected: selectedNodeId === id,
    });

    const agentNode = (id: string, x: number, y: number): Node => {
      const a = byId[id];
      return {
        id,
        type: "agent",
        position: { x, y },
        data: {
          label: a.name,
          autonomyLevel: a.autonomyLevel,
          trustScore: a.trustScore,
          ...stateFlags(id),
        },
      };
    };

    return [
      {
        id: "intake",
        type: "stage",
        position: { x: 0, y: 200 },
        data: {
          title: "Intake",
          subtitle: activeRun.title,
          badge: activeRun.id,
          ...stateFlags("intake"),
        },
      },
      agentNode("orchestrator", 240, 200),
      agentNode("procurement", 480, 20),
      agentNode("finance", 480, 140),
      agentNode("support", 480, 260),
      agentNode("hr-ops", 480, 380),
      agentNode("critic", 720, 200),
      {
        id: "twin",
        type: "twin",
        position: { x: 960, y: 184 },
        data: {
          beforeRisk: activeRun.simulation.beforeRisk,
          afterRisk: activeRun.simulation.afterRisk,
          costUsd: activeRun.simulation.costUsd,
          isLive,
          ...stateFlags("twin"),
        },
      },
      {
        id: "gate",
        type: "gate",
        position: { x: 1265, y: 200 },
        data: {
          verdict: activeRun.authority.verdict,
          actingAgentName: activeRun.authority.actingAgentName,
          agentLevel: activeRun.authority.agentLevel,
          ...stateFlags("gate"),
        },
      },
      {
        id: "approval",
        type: "stage",
        position: { x: 1525, y: 200 },
        data: {
          title: isApproved ? "Executed" : "Execute / Escalate",
          subtitle: isApproved ? "PO approved" : activeRun.authority.verdict,
          ...stateFlags("approval"),
        },
      },
      {
        id: "outcome",
        type: "stage",
        position: { x: 1765, y: 200 },
        data: {
          title: "Outcome & Brief",
          subtitle: activeRun.trustDelta,
          ...stateFlags("outcome"),
        },
      },
    ];
  }, [
    agents,
    activeRun,
    activeNodeId,
    selectedNodeId,
    completedNodeIds,
    visitedNodeIds,
    isApproved,
    isLive,
  ]);

  const edges: Edge[] = useMemo(() => {
    const pairs: [string, string, string][] = [
      ["e-intake-orch", "intake", "orchestrator"],
      ["e-orch-proc", "orchestrator", "procurement"],
      ["e-orch-fin", "orchestrator", "finance"],
      ["e-orch-sup", "orchestrator", "support"],
      ["e-orch-hr", "orchestrator", "hr-ops"],
      ["e-proc-critic", "procurement", "critic"],
      ["e-fin-critic", "finance", "critic"],
      ["e-sup-critic", "support", "critic"],
      ["e-hr-critic", "hr-ops", "critic"],
      ["e-critic-twin", "critic", "twin"],
      ["e-twin-gate", "twin", "gate"],
      ["e-gate-app", "gate", "approval"],
      ["e-app-out", "approval", "outcome"],
    ];

    return pairs.map(([id, source, target]) => {
      const active = activeEdgeId === id;
      const visited = visitedEdgeIds.has(id);
      const markerColor = active ? "#D4FF3A" : visited ? "#8E8E93" : "#26262A";

      return {
        id,
        source,
        target,
        type: "beam",
        markerEnd: {
          type: MarkerType.ArrowClosed,
          width: 12,
          height: 12,
          color: markerColor,
        },
        data: {
          active,
          visited,
        },
      };
    });
  }, [activeEdgeId, visitedEdgeIds]);

  return (
    <div className="relative w-full h-full flex">
      <IncidentFeed />

      <div
        className={`flex-1 h-full min-w-0 transition-[padding] duration-200 ${
          inspectorOpen ? "sm:pr-[368px]" : ""
        }`}
      >
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          edgeTypes={edgeTypes}
          onNodeClick={(_event, node) => selectNode(node.id)}
          fitView
          fitViewOptions={{ padding: 0.08 }}
          minZoom={0.25}
          maxZoom={1.5}
        >
          <CanvasFitter inspectorOpen={inspectorOpen} />
          <Background variant={BackgroundVariant.Dots} color="#26262A" gap={20} size={1.2} />
          <Controls position="bottom-left" className="!mb-24 !ml-3" />
        </ReactFlow>
      </div>

      <InspectorDrawer />
      <TimelineScrubber />
    </div>
  );
}
