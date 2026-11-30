import { Handle, Position, type NodeProps } from "@xyflow/react";
import { Check, ShieldAlert, ShieldCheck } from "lucide-react";
import { NumberTicker } from "../../../components/common/NumberTicker";
import type { AutonomyLevel } from "../../../types/operations";

export interface AgentNodeData {
  label: string;
  autonomyLevel: AutonomyLevel;
  trustScore: number;
  isActive?: boolean;
  isCompleted?: boolean;
  isDimmed?: boolean;
  isSelected?: boolean;
}

export interface TwinNodeData {
  beforeRisk: number;
  afterRisk: number;
  costUsd: number;
  isLive?: boolean;
  isActive?: boolean;
  isCompleted?: boolean;
  isDimmed?: boolean;
  isSelected?: boolean;
}

export interface GateNodeData {
  verdict: "AUTO_EXECUTE" | "REQUIRE_APPROVAL" | "BLOCKED";
  actingAgentName: string;
  agentLevel: AutonomyLevel;
  isActive?: boolean;
  isCompleted?: boolean;
  isDimmed?: boolean;
  isSelected?: boolean;
}

export interface StageNodeData {
  title: string;
  subtitle: string;
  badge?: string;
  isActive?: boolean;
  isCompleted?: boolean;
  isDimmed?: boolean;
  isSelected?: boolean;
}

function nodeContainerClass(isActive?: boolean, isSelected?: boolean, isDimmed?: boolean): string {
  const opacity = isDimmed ? "opacity-40" : "opacity-100";
  if (isActive) {
    return `${opacity} border-[var(--accent)] bg-[var(--surface)] shadow-[0_0_0_1px_var(--accent)]`;
  }
  if (isSelected) {
    return `${opacity} border-[var(--text)] bg-[var(--surface-2)]`;
  }
  return `${opacity} border-[var(--border)] bg-[var(--surface)] hover:border-[var(--border-strong)]`;
}

export function AgentNode({ data }: NodeProps) {
  const d = data as unknown as AgentNodeData;
  return (
    <div
      className={`w-48 rounded-[8px] border px-3.5 py-3 transition-all ${nodeContainerClass(
        d.isActive,
        d.isSelected,
        d.isDimmed,
      )}`}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0"
      />
      <div className="flex items-center justify-between gap-2">
        <span className="text-[13px] font-medium text-[var(--text)] truncate">{d.label}</span>
        <div className="flex items-center gap-1.5 shrink-0">
          {d.isCompleted && !d.isActive && (
            <Check className="w-3.5 h-3.5 text-[var(--success)]" strokeWidth={2.25} />
          )}
          <span className="num text-xs font-medium px-1.5 py-0.5 rounded-[4px] border border-[var(--border-strong)] bg-[var(--surface-2)] text-[var(--text)]">
            {d.autonomyLevel}
          </span>
        </div>
      </div>
      <div className="mt-2 flex items-center justify-between text-xs text-[var(--muted)]">
        <span>Trust</span>
        <span className="num text-[var(--text)]">{d.trustScore.toFixed(1)}%</span>
      </div>
      <Handle
        type="source"
        position={Position.Right}
        className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0"
      />
    </div>
  );
}

export function TwinNode({ data }: NodeProps) {
  const d = data as unknown as TwinNodeData;
  return (
    <div
      className={`w-64 rounded-[8px] border px-4 py-3.5 transition-all ${nodeContainerClass(
        d.isActive,
        d.isSelected,
        d.isDimmed,
      )}`}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0"
      />
      <div className="flex items-center justify-between gap-2 text-xs text-[var(--muted)] uppercase tracking-wider">
        <span>Digital Twin</span>
        <div className="flex items-center gap-1.5">
          {d.isCompleted && !d.isActive && (
            <Check className="w-3.5 h-3.5 text-[var(--success)]" strokeWidth={2.25} />
          )}
          <span className="num">Monte Carlo</span>
        </div>
      </div>
      <div className="mt-2.5 flex items-end justify-between gap-3">
        <div>
          <div className="text-xs text-[var(--muted)]">Risk Score</div>
          <div className="font-display text-3xl font-bold leading-none mt-1 flex items-baseline gap-2">
            <span className="num text-base text-[var(--muted)] line-through">{d.beforeRisk}</span>
            <NumberTicker
              value={d.afterRisk}
              className={d.isLive || d.isActive ? "text-[var(--accent)]" : "text-[var(--text)]"}
            />
          </div>
        </div>
        <div className="text-right">
          <div className="text-xs text-[var(--muted)]">Est. Cost</div>
          <div className="font-display text-xl font-semibold text-[var(--text)] leading-none mt-1">
            <NumberTicker value={d.costUsd} prefix="$" />
          </div>
        </div>
      </div>
      <Handle
        type="source"
        position={Position.Right}
        className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0"
      />
    </div>
  );
}

export function GateNode({ data }: NodeProps) {
  const d = data as unknown as GateNodeData;
  const auto = d.verdict === "AUTO_EXECUTE";
  return (
    <div
      className={`w-52 rounded-[8px] border px-3.5 py-3 transition-all ${nodeContainerClass(
        d.isActive,
        d.isSelected,
        d.isDimmed,
      )}`}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0"
      />
      <div className="flex items-center justify-between gap-2">
        <span className="text-[13px] font-medium text-[var(--text)]">Authority Gate</span>
        {auto ? (
          <ShieldCheck className="w-4 h-4 text-[var(--success)] shrink-0" />
        ) : (
          <ShieldAlert className="w-4 h-4 text-[var(--warning)] shrink-0" />
        )}
      </div>
      <div className="mt-2 flex items-center justify-between text-xs gap-2">
        <span className="text-[var(--muted)] truncate">
          {d.actingAgentName} ({d.agentLevel})
        </span>
        <span className={`num font-medium shrink-0 ${auto ? "text-[var(--success)]" : "text-[var(--warning)]"}`}>
          {auto ? "AUTO" : "ESCALATE"}
        </span>
      </div>
      <Handle
        type="source"
        position={Position.Right}
        className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0"
      />
    </div>
  );
}

export function StageNode({ data }: NodeProps) {
  const d = data as unknown as StageNodeData;
  return (
    <div
      className={`w-48 rounded-[8px] border px-3.5 py-3 transition-all ${nodeContainerClass(
        d.isActive,
        d.isSelected,
        d.isDimmed,
      )}`}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0"
      />
      <div className="flex items-center justify-between gap-2">
        <span className="text-[13px] font-medium text-[var(--text)] truncate">{d.title}</span>
        <div className="flex items-center gap-1.5 shrink-0">
          {d.isCompleted && !d.isActive && (
            <Check className="w-3.5 h-3.5 text-[var(--success)]" strokeWidth={2.25} />
          )}
          {d.badge && <span className="num text-xs text-[var(--muted)]">{d.badge}</span>}
        </div>
      </div>
      <div className="mt-1.5 text-xs text-[var(--muted)] truncate">{d.subtitle}</div>
      <Handle
        type="source"
        position={Position.Right}
        className="!bg-[var(--border-strong)] !w-2 !h-2 !border-0"
      />
    </div>
  );
}
