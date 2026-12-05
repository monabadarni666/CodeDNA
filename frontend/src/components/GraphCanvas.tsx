import { useMemo, useState } from 'react'
import { Expand, GitFork, Minus, Plus, Sparkles } from 'lucide-react'
import { GRAPH_NODE_LIMIT, graphSubset, layoutGraph, shortPath } from '../lib/graph'
import type { DependencyGraph, GraphNode } from '../lib/types'

type Props = { data: DependencyGraph | null; sample: boolean }

export default function GraphCanvas({ data, sample }: Props) {
  const [zoom, setZoom] = useState(1)
  const [focused, setFocused] = useState<string | null>(null)
  const subset = useMemo(() => data ? graphSubset(data) : null, [data])
  const nodes = useMemo(() => subset ? layoutGraph(subset) : [], [subset])
  const lookup = useMemo(() => new Map(nodes.map(n => [n.id, n])), [nodes])
  const selected: GraphNode | undefined = lookup.get(focused ?? '') ?? nodes[0]
  const selectedId = selected?.id
  const connected = useMemo(() => new Set((subset?.edges ?? []).filter(e => e.source === selectedId || e.target === selectedId).flatMap(e => [e.source, e.target])), [subset, selectedId])

  if (!data || !subset) return <div className="graph-empty"><GitFork size={34} /><h3>No graph loaded</h3><p>Run an analysis to explore functions and call candidates.</p></div>

  return <div className="graph-shell">
    <div className="graph-toolbar">
      <div className="graph-mini-label"><span className="live-dot pink" /> FUNCTION DEPENDENCY MAP <span className="muted">· {data.node_count} nodes / {data.edge_count} links</span></div>
      <div className="graph-controls">
        <button title="Zoom out" aria-label="Zoom out" onClick={() => setZoom(z => Math.max(0.65, Math.round((z - 0.15) * 100) / 100))}><Minus size={15} /></button>
        <span>{Math.round(zoom * 100)}%</span>
        <button title="Zoom in" aria-label="Zoom in" onClick={() => setZoom(z => Math.min(1.65, Math.round((z + 0.15) * 100) / 100))}><Plus size={15} /></button>
        <button title="Reset graph zoom" aria-label="Reset graph zoom" onClick={() => { setZoom(1); setFocused(null) }}><Expand size={15} /></button>
      </div>
    </div>
    <div className="graph-stage">
      <svg className="graph-svg" viewBox="0 0 1000 560" aria-label={`Dependency graph of ${data.node_count} nodes and ${data.edge_count} edges`} role="img">
        <defs>
          <pattern id="grid-pattern" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M 40 0 L 0 0 0 40" fill="none" stroke="#a95b8850" strokeWidth="0.5" /></pattern>
          <marker id="graph-arrow" markerWidth="9" markerHeight="9" refX="8" refY="3" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L0,6 L9,3 z" fill="#fb6dbb" /></marker>
          <filter id="graph-glow"><feGaussianBlur stdDeviation="8" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
        </defs>
        <rect x="0" y="0" width="1000" height="560" fill="url(#grid-pattern)" />
        <g transform={`translate(${500 - 500 * zoom}, ${280 - 280 * zoom}) scale(${zoom})`}>
          {subset.edges.map((edge, i) => {
            const a = lookup.get(edge.source)
            const b = lookup.get(edge.target)
            if (!a || !b) return null
            const active = edge.source === selectedId || edge.target === selectedId
            const d = `M${a.x},${a.y} Q${(a.x + b.x) / 2 + 42},${(a.y + b.y) / 2 - 35} ${b.x},${b.y}`
            return <path key={`${edge.source}-${edge.target}-${i}`} d={d} stroke={active ? '#fa84c6' : '#915a84'} strokeWidth={active ? 2.3 : 1.2} strokeOpacity={active ? 0.95 : 0.45} fill="none" markerEnd="url(#graph-arrow)" strokeDasharray={edge.confidence === 'candidate' ? '5 5' : undefined} />
          })}
          {nodes.map((node, i) => {
            const active = node.id === selectedId
            const dim = selectedId && !active && !connected.has(node.id)
            return <g key={node.id} className="graph-node" transform={`translate(${node.x} ${node.y})`} tabIndex={0} role="button" aria-label={`Inspect ${node.qualified_name}`} onClick={() => setFocused(node.id)} onKeyDown={(e: { key: string; preventDefault: () => void }) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setFocused(node.id) } }} opacity={dim ? 0.53 : 1}>
              {active && <circle r="33" fill="#f85cad" opacity=".17" filter="url(#graph-glow)" />}
              <circle r="25" stroke={active ? '#ff97d2' : '#bb779f'} strokeWidth={active ? 2.5 : 1.5} fill={active ? '#631c4e' : '#221625'} />
              <circle r="8" fill={node.kind === 'class' ? '#d5a3ff' : i % 3 === 0 ? '#ff77c3' : '#f6a4d6'} />
              <text x="0" y="49" textAnchor="middle" fontSize="15" fontWeight="650" fill="#fff0f8">{node.name.length > 19 ? node.name.slice(0, 17) + '…' : node.name}</text>
              <text x="0" y="65" textAnchor="middle" fontSize="10" fill="#b393ad">{node.kind}</text>
            </g>
          })}
        </g>
      </svg>
      {nodes.length === 0 && <div className="graph-stage-overlay">No Python symbols detected.</div>}
      <div className="graph-grid-label"><Sparkles size={13}/> {sample ? 'SAMPLE GRAPH' : 'LIVE REPOSITORY'}</div>
    </div>
    <div className="graph-bottom">
      <div className="graph-legend"><span><i className="legend-node" /> Symbol</span><span><i className="legend-edge" /> Candidate call</span><span><i className="legend-selected" /> Selected</span></div>
      {selected && <div className="graph-selection"><span className="code-label">{selected.kind.toUpperCase()}</span><strong>{selected.qualified_name}</strong><span title={selected.file}>{shortPath(selected.file)}</span><span>Line {selected.line}</span></div>}
    </div>
    {data.node_count > GRAPH_NODE_LIMIT && <p className="graph-limit-note">Showing the first {GRAPH_NODE_LIMIT} of {data.node_count} nodes to keep the visualization responsive.</p>}
  </div>
}
