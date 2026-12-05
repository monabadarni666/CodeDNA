import type { DependencyGraph, GraphNode } from './types'

export interface PlacedNode extends GraphNode { x: number; y: number }
export const GRAPH_NODE_LIMIT = 48

// Stable, bounded layout. Edges are "caller -> callee"; higher-dependency nodes
// appear at the right. For complex graphs this is a readable overview, not a DAG proof.
export function layoutGraph(graph: DependencyGraph, limit = GRAPH_NODE_LIMIT): PlacedNode[] {
  const nodes = graph.nodes.slice(0, Math.max(0, limit))
  const visible = new Set(nodes.map(n => n.id))
  const deps = new Map(nodes.map(n => [n.id, 0]))
  for (const edge of graph.edges) {
    if (visible.has(edge.source) && visible.has(edge.target)) {
      deps.set(edge.target, (deps.get(edge.target) ?? 0) + 1)
    }
  }
  const sorted = [...nodes].sort((a, b) => (deps.get(b.id) ?? 0) - (deps.get(a.id) ?? 0) || a.id.localeCompare(b.id))
  const columns = Math.min(5, Math.max(1, Math.ceil(sorted.length / 5)))
  const rows = Math.ceil(sorted.length / columns)
  return sorted.map((node, index) => {
    const col = Math.floor(index / rows)
    const row = index % rows
    const countInCol = Math.min(rows, sorted.length - col * rows)
    return {
      ...node,
      x: columns === 1 ? 500 : 110 + (col * 780) / (columns - 1),
      y: countInCol === 1 ? 290 : 100 + (row * 380) / (countInCol - 1),
    }
  })
}

export function graphSubset(graph: DependencyGraph, limit = GRAPH_NODE_LIMIT): DependencyGraph {
  const nodes = graph.nodes.slice(0, Math.max(0, limit))
  const ids = new Set(nodes.map(n => n.id))
  return { ...graph, nodes, edges: graph.edges.filter(e => ids.has(e.source) && ids.has(e.target)) }
}
export function shortSha(sha: string): string { return sha.length > 12 ? sha.slice(0, 8) : sha }
export function shortPath(path: string, max = 38): string { return path.length <= max ? path : `…${path.slice(-(max - 1))}` }
export function riskScore(value: number | null): string { return value === null ? 'N/A' : `${value}/100` }
