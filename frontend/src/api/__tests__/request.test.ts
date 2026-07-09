import { describe, it, expect, vi, beforeEach } from 'vitest'
import { request } from '../request'

describe('request', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    localStorage.clear()
  })

  it('succeeds with 200 response', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ code: 0, message: 'ok', data: { items: [] } }),
    } as Response)

    const res = await request<{ items: unknown[] }>('/api/health')
    expect(res.code).toBe(0)
    expect(res.data.items).toEqual([])
  })

  it('adds Authorization header when token present', async () => {
    localStorage.setItem('token', 'test-jwt')
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ code: 0, message: 'ok', data: null }),
    } as Response)

    await request('/api/chat/history?user_id=1')
    const callArgs = fetchSpy.mock.calls[0]
    const headers = callArgs[1]?.headers as Record<string, string>
    expect(headers['Authorization']).toBe('Bearer test-jwt')
  })

  it('redirects on 401 and clears token', async () => {
    localStorage.setItem('token', 'old-token')
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: false,
      status: 401,
      text: () => Promise.resolve('Unauthorized'),
    } as Response)

    await expect(request('/api/something')).rejects.toMatchObject({
      code: 401,
      isNetworkError: false,
    })
    expect(localStorage.getItem('token')).toBeNull()
  })

  it('throws structured error on non-401 HTTP failure', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce({
      ok: false,
      status: 500,
      text: () => Promise.resolve('Internal Server Error'),
    } as Response)

    try {
      await request('/api/fail')
      expect.fail('should have thrown')
    } catch (err: any) {
      expect(err.code).toBe(500)
      expect(err.message).toBe('Internal Server Error')
      expect(err.isNetworkError).toBe(false)
    }
  })

  it('throws network error on fetch rejection', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValueOnce(new TypeError('Failed to fetch'))

    try {
      await request('/api/test')
      expect.fail('should have thrown')
    } catch (err: any) {
      expect(err.code).toBe(0)
      expect(err.isNetworkError).toBe(true)
      expect(err.message).toContain('网络')
    }
  })

  it('throws timeout error on AbortError', async () => {
    // AbortError in DOM has name 'AbortError' — simulate what fetch throws on abort
    const abortErr = new DOMException('The operation was aborted', 'AbortError')
    vi.spyOn(globalThis, 'fetch').mockRejectedValueOnce(abortErr)

    try {
      await request('/api/slow')
      expect.fail('should have thrown')
    } catch (err: any) {
      expect(err.code).toBe(0)
      expect(err.isNetworkError).toBe(true)
      expect(err.message).toContain('超时')
    }
  })
})
