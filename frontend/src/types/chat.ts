import type { MemoryItem } from './memory'

export type MessageRole = 'user' | 'assistant' | 'system'

export interface ChatMessage {
  id: number
  role: MessageRole
  content: string
  time: string
  light?: boolean
  feedback?: number  // +1 thumbs up, -1 thumbs down, undefined = unrated
}

export interface ChatStatePayload {
  emotion: string
  riskLevel: number
  rhythmDelayMs: number
  usedMemories: Pick<MemoryItem, 'id' | 'type' | 'content' | 'note'>[]
  messages: ChatMessage[]
}
