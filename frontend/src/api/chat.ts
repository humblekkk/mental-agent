import { request } from './request'
import type { ChatMessage } from '../types/chat'
import type { MemoryItem } from '../types/memory'

export interface ChatRequest {
  message: string
  voice_input: boolean
}

export interface AgentDecisionSummary {
  emotion: string
  emotion_intensity: number
  risk_level: number
  intent: string
  conversation_stage: string
  response_strategy: string
  response_variant: number
  selected_memory_ids: number[]
  memory_usage_mode: string
  voice_delay_ms: number
  tts_rate: string
  safety_action: string | null
  confidence: number
}

export type MemoryReference = Pick<
  MemoryItem,
  'id' | 'type' | 'content' | 'note' | 'confidence' | 'accessCount' | 'lastAccessedAt'
> & {
  retrieval_score?: number
  retrieval_reason?: string
}

export interface ChatResponse {
  reply: string
  risk_level: number
  emotion: string
  emotion_score: number
  rhythm_delay_ms?: number
  tts_rate?: string
  used_memories: MemoryReference[]
  messages: ChatMessage[]
  agent_decision: AgentDecisionSummary
}

export function sendMessage(payload: ChatRequest) {
  return request<ChatResponse>('/api/chat', {
    method: 'POST',
    body: JSON.stringify(payload),
    timeoutMs: 45_000
  })
}

export function getChatHistory(limit = 30) {
  return request<{ items: ChatMessage[] }>(`/api/chat/history?limit=${limit}`)
}
