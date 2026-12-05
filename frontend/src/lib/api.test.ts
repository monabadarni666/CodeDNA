import { afterEach, describe, expect, it, vi } from 'vitest'
import { humanizeHttpError, requestJson } from './api'

afterEach(() => vi.unstubAllGlobals())

describe('CodeDNA API client', () => {
  it('uses same-origin /api requests without any API key header', async () => {
    const spy = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({ status: 'ok' }) }))
    vi.stubGlobal('fetch', spy)
    expect(await requestJson('/health')).toEqual({ status: 'ok' })
    const [url, options] = spy.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('/api/v1/health')
    expect(options.method).toBe('GET')
    expect(JSON.stringify(options)).not.toContain('Authorization')
  })
  it('posts JSON only to the intended path', async () => {
    const spy = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({ result: 1 }) }))
    vi.stubGlobal('fetch', spy)
    await requestJson('/repositories/graph', { repository: 'ai-review-demo' })
    const [url, options] = spy.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('/api/v1/repositories/graph')
    expect(JSON.parse(options.body as string)).toEqual({ repository: 'ai-review-demo' })
  })
  it('reports backend validation failure safely', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, status: 422, json: async () => ({ detail: 'Invalid repository' }) })))
    await expect(requestJson('/repositories/graph', { repository: 'bad' })).rejects.toThrow('HTTP 422: Invalid repository')
  })
  it('does not echo objects that might contain secrets', () => {
    expect(humanizeHttpError(500, { key: 'secret' })).not.toContain('secret')
  })
})
