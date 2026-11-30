import "@xyflow/react/dist/style.css";
import { useEffect, useMemo } from "react";
import {
  Background,
  BackgroundVariant,
  Controls,
  ReactFlow,
  useReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import { useMissionStore } from "../../stores/missionStore";
import { BeamEdge } from "./BeamEdge";
import { IncidentFeed } from "./IncidentFeed";
import { InspectorDrawer } from "./InspectorDrawer";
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
      void fitView({ padding: 0.14, duration: 200 });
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
    activeEdgeId,
    activeNodeId,
    selectedNodeId,
    inspectorOpen,
    approvedRunIds,
    selectNode,
  } = useMissionStore();

  const activeRun = runs.find((r) => r.id === activeRunId) || runs[0];
  const isApproved = Boolean(approvedRunIds[activeRun.id]);

  const nodes: Node[] = useMemo(() => {
    const byId = Object.fromEntries(agents.map((a) => [a.id, a]));
    const agentNode = (id: string, x: number, y: number): Node => {
      const a = byId[id];
      return {
        id,
        type: "agent",
        position: { x, y },
        data: {
          label: a.name,
          role: a.role,
          autonomyLevel: a.autonomyLevel,
          trustScore: a.trustScore,
          spendLimitUsd: a.spendLimitUsd,
          isActive: activeNodeId === id,
          isSelected: selectedNodeId === id,
        },
      };
    };

    return [
      {
        id: "intake",
        type: "stage",
        position: { x: 20, y: 210 },
        data: {
          title: "1. Intake",
          subtitle: activeRun.title,
          badge: activeRun.id,
          isActive: activeNodeId === "intake",
          isSelected: selectedNodeId === "intake",
        },
      },
      agentNode("orchestrator", 230, 210),
      agentNode("procurement", 460, 70),
      agentNode("finance", 460, 175),
      agentNode("support", 460, 280),
      agentNode("hr-ops", 460, 385),
      agentNode("critic", 690, 210),
      {
        id: "twin",
        type: "twin",
        position: { x: 920, y: 195 },
        data: {
          beforeRisk: activeRun.simulation.beforeRisk,
          afterRisk: activeRun.simulation.afterRisk,
          costUsd: activeRun.simulation.costUsd,
          isActive: activeNodeId === "twin",
          isSelected: selectedNodeId === "twin",
        },
      },
      {
        id: "gate",
        type: "gate",
        position: { x: 1175, y: 210 },
        data: {
          verdict: activeRun.authority.verdict,
          actingAgentName: activeRun.authority.actingAgentName,
          agentLevel: activeRun.authority.agentLevel,
          isActive: activeNodeId === "gate",
          isSelected: selectedNodeId === "gate",
        },
      },
      {
        id: "approval",
        type: "stage",
        position: { x: 1410, y: 140 },
        data: {
          title: isApproved ? "7. Executed" : "7. Execute / Escalate",
          subtitle: isApproved ? "PO approved" : activeRun.authority.verdict,
          isActive: activeNodeId === "approval",
          isSelected: selectedNodeId === "approval",
        },
      },
      {
        id: "outcome",
        type: "stage",
        position: { x: 1410, y: 280 },
        data: {
          title: "8. Outcome & Brief",
          subtitle: activeRun.trustDelta,
          isActive: activeNodeId === "outcome",
          isSelected: selectedNodeId === "outcome",
        },
      },
    ];
  }, [agents, activeRun, activeNodeId, selectedNodeId, isApproved]);

  const edges: Edge[] = useMemo(() => {
    const pairs: [string, string, string][] = [
      ["e-intake-orch", "intake", "orchestrator"],
      ["e-orch-proc", "orchestrator", "procurement"],
      ["e-orch-fin", "orchestrator", "finance"],
      ["e-orch-sup", "orchestrator", "support"],
      ["e-orch-hr", "orchestrator", "hr-ops"],
      ["e-proc-fin", "procurement", "finance"],
      ["e-fin-proc", "finance", "procurement"],
      ["e-sup-hr", "support", "hr-ops"],
      ["e-proc-critic", "procurement", "critic"],
      ["e-fin-critic", "finance", "critic"],
      ["e-hr-critic", "hr-ops", "critic"],
      ["e-critic-twin", "critic", "twin"],
      ["e-twin-gate", "twin", "gate"],
      ["e-gate-app", "gate", "approval"],
      ["e-gate-out", "gate", "outcome"],
      ["e-app-out", "approval", "outcome"],
    ];

    return pairs.map(([id, source, target]) => ({
      id,
      source,
      target,
      type: "beam",
      data: { active: activeEdgeId === id },
    }));
  }, [activeEdgeId]);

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
          fitViewOptions={{ padding: 0.14 }}
          minZoom={0.3}
          maxZoom={1.5}
        >
          <CanvasFitter inspectorOpen={inspectorOpen} />
          <Background variant={BackgroundVariant.Dots} color="#26262A" gap={20} size={1.2} />
          <Controls position="bottom-left" className="!mb-16 !ml-3" />
        </ReactFlow>
      </div>

      <InspectorDrawer />
    </div>
  );
}
