import type { MemoryItem } from './memory'

export type MessageRole = 'user' | 'assistant' | 'system'

export interface ChatMessage {
  id: number
  role: MessageRole
  content: string
  time: string
  light?: boolean
}

export interface ChatStatePayload {
  emotion: string
  riskLevel: number
  rhythmDelayMs: number
  usedMemories: Pick<MemoryItem, 'id' | 'type' | 'content' | 'note'>[]
  messages: ChatMessage[]
}
