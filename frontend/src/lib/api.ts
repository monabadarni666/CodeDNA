import { sessionAuthHeaders } from './sessionAuth'
import type { AIReview, AskResult, ChatMessage, DependencyGraph, FullAnalysis, GitHubCommits, GitHubImport, Health, TestDrafts } from './types'

export type Revisions = { repository: string; base_revision: string; target_revision: string }
export type AIRequest = Revisions & { confirm_external_processing: true }
const API = '/api/v1'

export function humanizeHttpError(status: number, detail: unknown): string {
  const safe = typeof detail === 'string'
    ? detail.slice(0, 400)
    : Array.isArray(detail)
      ? detail.slice(0, 2).map((d: unknown) => typeof d === 'object' && d !== null && 'msg' in d ? String(d.msg) : 'Invalid input').join('; ')
      : 'Unexpected server response'
  return `HTTP ${status}: ${safe}`
}

export async function requestJson<T>(path: string, data?: unknown, timeout = 45000): Promise<T> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeout)
  try {
    const res = await fetch(`${API}${path}`, {
      method: data === undefined ? 'GET' : 'POST',
      headers: { ...sessionAuthHeaders(), ...(data === undefined ? {} : { 'Content-Type': 'application/json' }) },
      ...(data === undefined ? {} : { body: JSON.stringify(data) }),
      signal: controller.signal,
    })
    let payload: unknown
    try { payload = await res.json() } catch { throw new Error(`HTTP ${res.status}: Invalid JSON response. Is the backend running?`) }
    if (!res.ok) {
      const detail = payload && typeof payload === 'object' && 'detail' in payload ? payload.detail : undefined
      throw new Error(humanizeHttpError(res.status, detail))
    }
    return payload as T
  } catch (error) {
    if (error instanceof Error && error.name === 'AbortError') throw new Error('Request timed out. The server may be busy; check its terminal before retrying.')
    if (error instanceof TypeError) throw new Error('Cannot reach CodeDNA backend. Start Uvicorn on 127.0.0.1:8001.')
    throw error
  } finally { clearTimeout(timer) }
}

export const codedna = {
  health: () => requestJson<Health>('/health', undefined, 6000),
  importGitHub: (repository_url: string) => requestJson<GitHubImport>('/github/import', { repository_url }, 120000),
  commits: (repository: string) => requestJson<GitHubCommits>(`/github/repositories/${encodeURIComponent(repository)}/commits`),
  analyze: (body: Revisions) => requestJson<FullAnalysis>('/repositories/full-analysis', body, 120000),
  graph: (repository: string) => requestJson<DependencyGraph>('/repositories/graph', { repository }, 120000),
  review: (body: AIRequest) => requestJson<AIReview>('/repositories/ai-review', body, 120000),
  tests: (body: AIRequest) => requestJson<TestDrafts>('/repositories/ai-tests', body, 120000),
  ask: (body: AIRequest & { question: string; history: ChatMessage[] }) => requestJson<AskResult>('/repositories/ask', body, 120000),
}
