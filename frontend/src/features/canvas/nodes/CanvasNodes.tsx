import { Handle, Position, type NodeProps } from "@xyflow/react";
import { ShieldAlert, ShieldCheck } from "lucide-react";
import { NumberTicker } from "../../../components/common/NumberTicker";
import type { AutonomyLevel } from "../../../types/operations";

export interface AgentNodeData {
  label: string;
  role: string;
  autonomyLevel: AutonomyLevel;
  trustScore: number;
  spendLimitUsd: number;
  isActive?: boolean;
  isSelected?: boolean;
}

export interface TwinNodeData {
  beforeRisk: number;
  afterRisk: number;
  costUsd: number;
  isActive?: boolean;
  isSelected?: boolean;
}

export interface GateNodeData {
  verdict: "AUTO_EXECUTE" | "REQUIRE_APPROVAL" | "BLOCKED";
  actingAgentName: string;
  agentLevel: AutonomyLevel;
  isActive?: boolean;
  isSelected?: boolean;
}

export interface StageNodeData {
  title: string;
  subtitle: string;
  badge?: string;
  isActive?: boolean;
  isSelected?: boolean;
}

function levelBadgeColor(level: AutonomyLevel): string {
  if (level === "L4") return "text-[var(--success)] border-[var(--success)]/40";
  if (level === "L3") return "text-[var(--accent)] border-[var(--accent)]/40";
  return "text-[var(--warning)] border-[var(--warning)]/40";
}

function nodeContainerClass(isActive?: boolean, isSelected?: boolean): string {
  if (isActive) {
    return "border-[var(--accent)] bg-[var(--surface)] shadow-[0_0_0_1px_var(--accent)]";
  }
  if (isSelected) {
    return "border-[var(--text)] bg-[var(--surface-2)]";
  }
  return "border-[var(--border)] bg-[var(--surface)] hover:border-[var(--border-strong)]";
}

export function AgentNode({ data }: NodeProps) {
  const d = data as unknown as AgentNodeData;
  return (
    <div
      className={`w-44 rounded-[8px] border px-3 py-2.5 transition-colors ${nodeContainerClass(
        d.isActive,
        d.isSelected,
      )}`}
    >
      <Handle type="target" position={Position.Left} className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0" />
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-[var(--text)] truncate">{d.label}</span>
        <span
          className={`num text-[10px] font-semibold px-1.5 py-0.5 rounded-[4px] border bg-[var(--surface-2)] ${levelBadgeColor(
            d.autonomyLevel,
          )}`}
        >
          {d.autonomyLevel}
        </span>
      </div>
      <div className="mt-1.5 flex items-center justify-between text-[11px] text-[var(--muted)]">
        <span>Trust</span>
        <span className="num text-[var(--text)]">{d.trustScore.toFixed(1)}%</span>
      </div>
      <Handle type="source" position={Position.Right} className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0" />
    </div>
  );
}

export function TwinNode({ data }: NodeProps) {
  const d = data as unknown as TwinNodeData;
  return (
    <div
      className={`w-56 rounded-[8px] border px-3.5 py-3 transition-colors ${nodeContainerClass(
        d.isActive,
        d.isSelected,
      )}`}
    >
      <Handle type="target" position={Position.Left} className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0" />
      <div className="flex items-center justify-between gap-2 text-[10px] text-[var(--muted)] uppercase tracking-wider whitespace-nowrap">
        <span>Digital Twin</span>
        <span className="num text-[var(--success)]">Monte Carlo</span>
      </div>
      <div className="mt-2 flex items-baseline justify-between gap-2">
        <div>
          <div className="text-[10px] text-[var(--muted)]">Risk Score</div>
          <div className="font-display text-xl font-semibold text-[var(--text)] leading-none mt-0.5">
            <span className="num text-sm text-[var(--muted)] line-through mr-1.5">
              {d.beforeRisk}
            </span>
            <NumberTicker value={d.afterRisk} className="text-[var(--accent)]" />
          </div>
        </div>
        <div className="text-right">
          <div className="text-[10px] text-[var(--muted)]">Est. Cost</div>
          <div className="font-display text-lg font-semibold text-[var(--text)] leading-none mt-0.5">
            <NumberTicker value={d.costUsd} prefix="$" />
          </div>
        </div>
      </div>
      <Handle type="source" position={Position.Right} className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0" />
    </div>
  );
}

export function GateNode({ data }: NodeProps) {
  const d = data as unknown as GateNodeData;
  const auto = d.verdict === "AUTO_EXECUTE";
  return (
    <div
      className={`w-48 rounded-[8px] border px-3 py-2.5 transition-colors ${nodeContainerClass(
        d.isActive,
        d.isSelected,
      )}`}
    >
      <Handle type="target" position={Position.Left} className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0" />
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-[var(--text)]">Authority Gate</span>
        {auto ? (
          <ShieldCheck className="w-3.5 h-3.5 text-[var(--success)]" />
        ) : (
          <ShieldAlert className="w-3.5 h-3.5 text-[var(--warning)]" />
        )}
      </div>
      <div className="mt-1.5 flex items-center justify-between text-[11px]">
        <span className="text-[var(--muted)]">
          {d.actingAgentName} ({d.agentLevel})
        </span>
        <span className={`num font-medium ${auto ? "text-[var(--success)]" : "text-[var(--warning)]"}`}>
          {auto ? "AUTO" : "ESCALATE"}
        </span>
      </div>
      <Handle type="source" position={Position.Right} className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0" />
    </div>
  );
}

export function StageNode({ data }: NodeProps) {
  const d = data as unknown as StageNodeData;
  return (
    <div
      className={`w-40 rounded-[8px] border px-3 py-2 transition-colors ${nodeContainerClass(
        d.isActive,
        d.isSelected,
      )}`}
    >
      <Handle type="target" position={Position.Left} className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0" />
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium text-[var(--text)] truncate">{d.title}</span>
        {d.badge && (
          <span className="num text-[10px] text-[var(--muted)]">{d.badge}</span>
        )}
      </div>
      <div className="mt-1 text-[11px] text-[var(--muted)] truncate">{d.subtitle}</div>
      <Handle type="source" position={Position.Right} className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0" />
    </div>
  );
}
