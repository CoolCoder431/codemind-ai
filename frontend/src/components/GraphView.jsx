import React from "react";
import { useMemo } from "react";
import { Background, Controls, MiniMap, ReactFlow } from "@xyflow/react";
import "@xyflow/react/dist/style.css";

function normalizeGraph(graph) {
  const rawNodes = Array.isArray(graph?.nodes) ? graph.nodes : [];
  const rawEdges = Array.isArray(graph?.edges) ? graph.edges : [];
  const nodes = rawNodes.slice(0, 180).map((node, index) => {
    const id = String(node.id ?? node.name ?? `node-${index}`);
    const col = index % 4;
    const row = Math.floor(index / 4);
    return {
      id,
      position: { x: col * 245, y: row * 125 },
      data: { label: node.label || node.name || node.id || `Node ${index + 1}` },
      type: "default",
      className: `graph-node ${node.type === "class" ? "class-node" : ""}`,
    };
  });
  const known = new Set(nodes.map((node) => node.id));
  const edges = rawEdges.slice(0, 350).map((edge, index) => {
    const source = String(edge.source ?? edge.from ?? edge.source_id ?? "");
    const target = String(edge.target ?? edge.to ?? edge.target_id ?? "");
    return { id: String(edge.id ?? `edge-${index}`), source, target, animated: false, type: "smoothstep", hidden: !known.has(source) || !known.has(target) };
  }).filter((edge) => !edge.hidden);
  return { nodes, edges };
}

export default function GraphView({ graph }) {
  const normalized = useMemo(() => normalizeGraph(graph), [graph]);
  if (!normalized.nodes.length) return <div className="graph-empty">No graph nodes were returned for this repository.</div>;
  return (
    <div className="graph-canvas">
      <div className="graph-count">{normalized.nodes.length} nodes · {normalized.edges.length} connections{normalized.nodes.length === 180 ? " · display limited" : ""}</div>
      <ReactFlow nodes={normalized.nodes} edges={normalized.edges} fitView fitViewOptions={{ padding: 0.2 }} nodesDraggable nodesConnectable={false} proOptions={{ hideAttribution: true }}>
        <Background color="#29303d" gap={22} size={1} />
        <MiniMap pannable zoomable nodeColor="#8b7cff" maskColor="rgba(9, 12, 18, 0.72)" />
        <Controls />
      </ReactFlow>
    </div>
  );
}
