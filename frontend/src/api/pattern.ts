import { request } from './request'

export function getPatterns() {
  return request<{ items: unknown[]; summaries: string[]; positive_changes: string[]; refreshed: boolean }>('/api/pattern')
}

export function refreshPatterns() {
  return request<{ items: unknown[]; summaries: string[]; positive_changes: string[]; refreshed: boolean }>('/api/pattern/refresh', { method: 'POST' })
}
