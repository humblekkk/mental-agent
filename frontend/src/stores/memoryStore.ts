import { defineStore } from 'pinia'
import { deleteMemory, getMemories, updateMemory } from '../api/memory'
import { mockMemories } from '../mock/memory'
import type { MemoryItem, MemoryType } from '../types/memory'

export type MemoryFilterType = 'all' | MemoryType

export const useMemoryStore = defineStore('memory', {
  state: () => ({
    memories: mockMemories as MemoryItem[],
    filterType: 'all' as MemoryFilterType,
    keyword: '',
    editingMemory: mockMemories[0] as MemoryItem | null,
    loading: false,
    error: null as string | null,
  }),
  getters: {
    filteredMemories(state) {
      return state.memories.filter((item) => {
        const matchesType = state.filterType === 'all' || item.type === state.filterType
        const matchesKeyword = !state.keyword || item.content.includes(state.keyword) || item.note.includes(state.keyword)
        return matchesType && matchesKeyword
      })
    }
  },
  actions: {
    setEditing(memory: MemoryItem) {
      this.editingMemory = { ...memory }
    },
    async loadMemories() {
      this.loading = true
      this.error = null
      try {
        const response = await getMemories(1)
        this.memories = response.data.items
        this.editingMemory = this.memories[0] ?? null
      } catch (e: any) {
        this.error = e?.message || '加载记忆失败'
        this.memories = mockMemories
        this.editingMemory = mockMemories[0] ?? null
      } finally {
        this.loading = false
      }
    },
    async saveEditing() {
      if (!this.editingMemory) return
      try {
        const response = await updateMemory(this.editingMemory.id, {
          type: this.editingMemory.type,
          content: this.editingMemory.content,
          note: this.editingMemory.note,
          importance: this.editingMemory.importance
        })
        this.editingMemory = response.data
      } catch {
        // Keep the optimistic local edit when the backend is unavailable.
      } finally {
        this.memories = this.memories.map((item) => (item.id === this.editingMemory?.id ? { ...this.editingMemory } : item))
      }
    },
    async removeMemory(id: number) {
      try {
        await deleteMemory(id)
      } catch {
        // Local fallback keeps the UI usable during backend startup.
      }
      this.memories = this.memories.filter((item) => item.id !== id)
      if (this.editingMemory?.id === id) this.editingMemory = this.memories[0] ?? null
    }
  }
})
