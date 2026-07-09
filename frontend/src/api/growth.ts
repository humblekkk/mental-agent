import { request } from './request'

export function getGrowthSummary() {
  return request<{ stats: unknown[]; trend: unknown[]; topics: string[]; pressure_sources: unknown[]; positive_changes: string[] }>('/api/growth/summary')
}

export function getEmotionTrend(days = 30) {
  return request<{ items: unknown[] }>(`/api/growth/emotion-trend?days=${days}`)
}
