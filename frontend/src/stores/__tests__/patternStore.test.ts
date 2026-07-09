import { describe, it, expect, vi, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { usePatternStore } from '../patternStore'

vi.mock('../../api/growth', () => ({
  getGrowthSummary: vi.fn(),
  getEmotionTrend: vi.fn(),
}))
vi.mock('../../api/pattern', () => ({
  getPatterns: vi.fn(),
  refreshPatterns: vi.fn(),
}))

import { getGrowthSummary, getEmotionTrend } from '../../api/growth'
import { getPatterns, refreshPatterns } from '../../api/pattern'

function createStore() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return usePatternStore()
}

describe('patternStore', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('starts with empty arrays', () => {
    const store = createStore()
    expect(store.stats).toHaveLength(0)
    expect(store.trend).toHaveLength(0)
    expect(store.loading).toBe(false)
    expect(store.error).toBeNull()
  })

  it('loadPatterns merges growth summary and pattern data', async () => {
    vi.mocked(getGrowthSummary).mockResolvedValueOnce({
      code: 0, message: 'ok', data: {
        stats: [{ title: '记录天数', value: '7', subtitle: '' }],
        trend: [{ date: '2026-01-01', score: 3 }],
        topics: ['工作'],
        pressure_sources: [{ name: '工作', count: 3 }],
        positive_changes: ['情绪更稳定'],
      },
    } as any)
    vi.mocked(getPatterns).mockResolvedValueOnce({
      code: 0, message: 'ok', data: {
        summaries: ['最近压力较大'],
        positive_changes: ['更愿意表达'],
      },
    } as any)

    const store = createStore()
    await store.loadPatterns()
    expect(store.stats).toHaveLength(1)
    expect(store.trend).toHaveLength(1)
    expect(store.topics).toEqual(['工作'])
    expect(store.patternSummaries).toEqual(['最近压力较大'])
    // positive_changes merged and deduplicated
    expect(store.positiveChanges).toHaveLength(2)
    expect(store.loading).toBe(false)
  })

  it('loadPatterns sets error on failure', async () => {
    vi.mocked(getGrowthSummary).mockRejectedValueOnce(new Error('Server error'))
    const store = createStore()
    await store.loadPatterns()
    expect(store.error).toBe('Server error')
    expect(store.loading).toBe(false)
  })

  it('refreshPatterns reloads data', async () => {
    vi.mocked(refreshPatterns).mockResolvedValueOnce({
      code: 0, message: 'ok', data: { summaries: ['新总结'], positive_changes: ['进步了'] },
    } as any)
    vi.mocked(getGrowthSummary).mockResolvedValueOnce({
      code: 0, message: 'ok', data: { stats: [], trend: [], topics: [], pressure_sources: [], positive_changes: [] },
    } as any)
    const store = createStore()
    await store.refreshPatterns()
    expect(store.patternSummaries).toEqual(['新总结'])
    expect(store.loading).toBe(false)
  })

  it('refreshPatterns sets error on failure', async () => {
    vi.mocked(refreshPatterns).mockRejectedValueOnce(new Error('timeout'))
    const store = createStore()
    await store.refreshPatterns()
    expect(store.error).toBe('timeout')
    expect(store.loading).toBe(false)
  })
})
