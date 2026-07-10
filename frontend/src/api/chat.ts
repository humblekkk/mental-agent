import { request } from './request'
import type { ChatMessage } from '../types/chat'
import type { MemoryItem } from '../types/memory'

export interface ChatRequest {
  user_id: number
  message: string
  voice_input: boolean
}

export interface ChatResponse {
  reply: string
  risk_level: number
  emotion: string
  emotion_score: number
  rhythm_delay_ms?: number
  tts_rate?: string
  used_memories: Pick<MemoryItem, 'id' | 'type' | 'content' | 'note'>[]
  messages: ChatMessage[]
}

export function sendMessage(payload: ChatRequest) {
  return request<ChatResponse>('/api/chat', {
    method: 'POST',
    body: JSON.stringify(payload)
  })
}

export function getChatHistory(userId: number, limit = 30) {
  return request<{ items: ChatMessage[] }>(`/api/chat/history?user_id=${userId}&limit=${limit}`)
}
