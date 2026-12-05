import { describe, expect, it } from 'vitest'
import { graphSubset, layoutGraph, riskScore, shortSha } from './graph'
import { sampleGraph } from '../fixtures/sample'

describe('repository graph layout', () => {
  it('places each node once with bounded numeric coordinates', () => {
    const nodes = layoutGraph(sampleGraph)
    expect(nodes).toHaveLength(3)
    expect(new Set(nodes.map(n => n.id)).size).toBe(3)
    for (const n of nodes) {
      expect(n.x).toBeGreaterThanOrEqual(0)
      expect(n.x).toBeLessThanOrEqual(1000)
      expect(n.y).toBeGreaterThanOrEqual(0)
      expect(n.y).toBeLessThanOrEqual(560)
    }
  })
  it('limits large graph views and removes edges with invisible endpoints', () => {
    const g = graphSubset(sampleGraph, 1)
    expect(g.nodes).toHaveLength(1)
    expect(g.edges).toHaveLength(0)
  })
  it('is deterministic and handles empty graph', () => {
    expect(layoutGraph(sampleGraph)).toEqual(layoutGraph(sampleGraph))
    expect(layoutGraph({ ...sampleGraph, nodes: [], edges: [] })).toEqual([])
  })
  it('uses appropriate short labels', () => {
    expect(shortSha('123456789abcdef')).toBe('12345678')
    expect(riskScore(null)).toBe('N/A')
    expect(riskScore(64)).toBe('64/100')
  })
})
