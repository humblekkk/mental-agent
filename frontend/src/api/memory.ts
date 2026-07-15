import { request } from './request'
import type { MemoryItem, MemoryType } from '../types/memory'

export interface MemoryPayload {
  type: MemoryType
  content: string
  note?: string
  importance: number
}

export function getMemories(type = 'all', keyword = '') {
  const params = new URLSearchParams()
  if (type !== 'all') params.set('type', type)
  if (keyword) params.set('keyword', keyword)
  return request<{ items: MemoryItem[] }>(`/api/memory?${params.toString()}`)
}

export function createMemory(payload: MemoryPayload) {
  return request<MemoryItem>('/api/memory', {
    method: 'POST',
    body: JSON.stringify(payload)
  })
}

export function updateMemory(id: number, payload: Partial<MemoryPayload>) {
  return request<MemoryItem>(`/api/memory/${id}`, {
    method: 'PUT',
    body: JSON.stringify(payload)
  })
}

export function deleteMemory(id: number) {
  return request<{ id: number }>(`/api/memory/${id}`, { method: 'DELETE' })
}
