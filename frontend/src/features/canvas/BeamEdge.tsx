import { BaseEdge, getBezierPath, type EdgeProps } from "@xyflow/react";

interface BeamEdgeData {
  active?: boolean;
}

export function BeamEdge(props: EdgeProps) {
  const { id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, data } = props;
  const [path] = getBezierPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
  });

  const active = Boolean((data as BeamEdgeData | undefined)?.active);

  return (
    <>
      <BaseEdge
        id={id}
        path={path}
        style={{
          stroke: active ? "var(--accent)" : "var(--border-strong)",
          strokeWidth: active ? 1.75 : 1,
          transition: "stroke 220ms cubic-bezier(0.2, 0.8, 0.2, 1)",
        }}
      />
      {active && (
        <circle r="3.5" fill="var(--accent)" className="beam-dot">
          <animateMotion dur="0.9s" repeatCount="indefinite" path={path} />
        </circle>
      )}
    </>
  );
}
