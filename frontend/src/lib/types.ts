export type RiskLevel = 'none' | 'low' | 'medium' | 'high' | 'unknown'
export type Severity = 'low' | 'medium' | 'high'
export type Tab = 'overview' | 'graph' | 'review' | 'tests' | 'ask'

export interface Commit { sha: string; subject: string; authored_at: string }
export interface GitHubImport { repository: string; source_url: string; reused: boolean; commits: Commit[] }
export interface GitHubCommits { repository: string; commits: Commit[] }
export interface Health { status: string; service: string; version: string }

export interface GraphNode {
  id: string
  name: string
  qualified_name: string
  kind: 'class' | 'function' | 'method'
  file: string
  line: number
  end_line: number | null
}
export interface GraphEdge { source: string; target: string; relationship: 'calls'; confidence: 'candidate'; call_lines: number[] }
export interface DependencyGraph {
  repository: string
  file_count: number
  node_count: number
  edge_count: number
  nodes: GraphNode[]
  edges: GraphEdge[]
  impact: null | { changed_symbol: string; direct_callers: string[]; indirect_callers: string[] }
}

export interface SymbolRisk {
  old_path: string | null
  new_path: string | null
  qualified_name: string
  kind: 'function' | 'method'
  change_type: 'added' | 'deleted' | 'modified'
  graph_matched: boolean
  score: number | null
  level: Exclude<RiskLevel, 'none'>
  direct_count: number
  indirect_count: number
  impacted_file_count: number
  direct_callers: string[]
  indirect_callers: string[]
  reasons: string[]
}
export interface FullAnalysis {
  repository: string
  base_commit: string
  target_commit: string
  summary: {
    changed_file_count: number
    changed_python_file_count: number
    changed_symbol_count: number
    scored_count: number
    unknown_count: number
    highest_level: RiskLevel
  }
  files: Array<{ change_type: string; old_path: string | null; new_path: string | null }>
  symbols: SymbolRisk[]
  methodology: string
  notes: string[]
}
export interface AIReview {
  repository: string; base_commit: string; target_commit: string; model: string
  summary: string
  findings: Array<{ title: string; severity: Severity; explanation: string; evidence_ids: string[]; test_recommendation: string }>
  overall_recommendation: string; evidence_count: number; warning: string
}
export interface TestDrafts {
  repository: string; base_commit: string; target_commit: string; model: string
  summary: string
  drafts: Array<{ title: string; rationale: string; evidence_ids: string[]; pytest_code: string; assumptions: string; syntax_valid: boolean }>
  evidence_count: number; warning: string
}
export type ChatRole = 'user' | 'assistant'
export interface ChatMessage { role: ChatRole; content: string }
export interface AskCitation { evidence_id: string; revision: string; commit: string; path: string; qualified_name: string; start_line: number; end_line: number; snippet: string; truncated: boolean }
export interface AskResult {
  repository: string; base_commit: string; target_commit: string; model: string
  question: string; status: 'supported' | 'insufficient_evidence'
  answer: string; citations: AskCitation[]; limitations: string; suggested_questions: string[]
  evidence_count: number; warning: string
}
