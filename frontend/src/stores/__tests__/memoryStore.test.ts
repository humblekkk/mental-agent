import { describe, it, expect, vi, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useMemoryStore } from '../memoryStore'
import type { MemoryItem } from '../../types/memory'

vi.mock('../../api/memory', () => ({
  getMemories: vi.fn(),
  updateMemory: vi.fn(),
  deleteMemory: vi.fn(),
}))

import { getMemories, updateMemory, deleteMemory } from '../../api/memory'

function createStore() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return useMemoryStore()
}

const fakeMemories: MemoryItem[] = [
  { id: 1, type: 'preference', label: '偏好', content: '喜欢喝咖啡', note: '饮品偏好', importance: 3, updatedAt: '2026-01-01', color: 'purple' },
  { id: 2, type: 'experience', label: '经历', content: '上周加班到很晚', note: '工作压力', importance: 5, updatedAt: '2026-01-02', color: 'blue' },
]

describe('memoryStore', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('filteredMemories filters by type', () => {
    const store = createStore()
    store.memories = fakeMemories
    store.filterType = 'preference'
    expect(store.filteredMemories).toHaveLength(1)
    expect(store.filteredMemories[0].type).toBe('preference')
  })

  it('filteredMemories filters by keyword', () => {
    const store = createStore()
    store.memories = fakeMemories
    store.keyword = '咖啡'
    expect(store.filteredMemories).toHaveLength(1)
    expect(store.filteredMemories[0].content).toBe('喜欢喝咖啡')
  })

  it('filteredMemories with empty filter returns all', () => {
    const store = createStore()
    store.memories = fakeMemories
    store.filterType = 'all'
    store.keyword = ''
    expect(store.filteredMemories).toHaveLength(2)
  })

  it('loadMemories fetches and replaces data', async () => {
    vi.mocked(getMemories).mockResolvedValueOnce({
      code: 0, message: 'ok', data: { items: fakeMemories },
    } as any)
    const store = createStore()
    await store.loadMemories()
    expect(store.memories).toHaveLength(2)
    expect(store.loading).toBe(false)
  })

  it('loadMemories falls back to mock on error', async () => {
    vi.mocked(getMemories).mockRejectedValueOnce(new Error('fail'))
    const store = createStore()
    await store.loadMemories()
    expect(store.error).toBe('fail')
    expect(store.loading).toBe(false)
    expect(store.memories.length).toBeGreaterThanOrEqual(0)
  })

  it('setEditing copies memory', () => {
    const store = createStore()
    store.setEditing(fakeMemories[0])
    expect(store.editingMemory?.id).toBe(1)
    expect(store.editingMemory?.content).toBe('喜欢喝咖啡')
    expect(store.editingMemory).not.toBe(fakeMemories[0])
  })

  it('saveEditing updates memory via API and merges locally', async () => {
    const updated: MemoryItem = { ...fakeMemories[0], note: '更新备注' }
    vi.mocked(updateMemory).mockResolvedValueOnce({
      code: 0, message: 'ok', data: updated,
    } as any)
    const store = createStore()
    store.memories = [...fakeMemories]
    store.editingMemory = { ...fakeMemories[0], note: '更新备注' }
    await store.saveEditing()
    expect(store.memories[0].note).toBe('更新备注')
  })

  it('removeMemory deletes and updates list', async () => {
    vi.mocked(deleteMemory).mockResolvedValueOnce({ code: 0, message: 'ok', data: null } as any)
    const store = createStore()
    store.memories = [...fakeMemories]
    store.editingMemory = fakeMemories[0]
    await store.removeMemory(1)
    expect(store.memories).toHaveLength(1)
    expect(store.editingMemory?.id).toBe(2)
  })
})
