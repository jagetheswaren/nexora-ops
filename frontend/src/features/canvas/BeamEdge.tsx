import { BaseEdge, getSmoothStepPath, type EdgeProps } from "@xyflow/react";

interface BeamEdgeData {
  active?: boolean;
  visited?: boolean;
}

export function BeamEdge(props: EdgeProps) {
  const {
    id,
    sourceX,
    sourceY,
    targetX,
    targetY,
    sourcePosition,
    targetPosition,
    markerEnd,
    data,
  } = props;

  const [path] = getSmoothStepPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
    borderRadius: 8,
  });

  const edgeData = data as BeamEdgeData | undefined;
  const active = Boolean(edgeData?.active);
  const visited = Boolean(edgeData?.visited);

  const stroke = active ? "#D4FF3A" : visited ? "#8E8E93" : "#26262A";

  return (
    <>
      <BaseEdge
        id={id}
        path={path}
        markerEnd={markerEnd}
        style={{
          stroke,
          strokeWidth: 1,
          transition: "stroke 200ms cubic-bezier(0.2, 0.8, 0.2, 1)",
        }}
      />
      {active && (
        <circle r="3" fill="#D4FF3A" className="beam-dot">
          <animateMotion dur="0.8s" repeatCount="indefinite" path={path} />
        </circle>
      )}
    </>
  );
}
