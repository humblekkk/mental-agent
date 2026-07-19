export type MemoryType = 'profile' | 'preference' | 'experience' | 'issue' | 'pattern'

export interface MemoryItem {
  id: number
  type: MemoryType
  label: string
  content: string
  note: string
  importance: number
  confidence?: number
  accessCount?: number
  lastAccessedAt?: string
  retrievalScore?: number
  retrievalReason?: string
  updatedAt: string
  color: 'purple' | 'green' | 'blue' | 'orange'
}
