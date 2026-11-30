import { BaseEdge, getSmoothStepPath, type EdgeProps } from "@xyflow/react";

interface BeamEdgeData {
  active?: boolean;
  visited?: boolean;
  dimmed?: boolean;
}

export function BeamEdge(props: EdgeProps) {
  const { id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, data } = props;
  const [path] = getSmoothStepPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
    borderRadius: 12,
  });

  const edgeData = data as BeamEdgeData | undefined;
  const active = Boolean(edgeData?.active);
  const visited = Boolean(edgeData?.visited);
  const dimmed = Boolean(edgeData?.dimmed);

  return (
    <>
      <BaseEdge
        id={id}
        path={path}
        style={{
          stroke: active
            ? "var(--accent)"
            : visited
              ? "var(--border-strong)"
              : "var(--border)",
          strokeWidth: active ? 2 : visited ? 1.5 : 1,
          opacity: dimmed ? 0.35 : 1,
          transition: "stroke 220ms cubic-bezier(0.2, 0.8, 0.2, 1), opacity 220ms",
        }}
      />
      {active && (
        <circle r="4" fill="var(--accent)" className="beam-dot">
          <animateMotion dur="0.8s" repeatCount="indefinite" path={path} />
        </circle>
      )}
    </>
  );
}
