export type MemoryType = 'profile' | 'preference' | 'experience' | 'issue' | 'pattern'

export interface MemoryItem {
  id: number
  type: MemoryType
  label: string
  content: string
  note: string
  importance: number
  updatedAt: string
  color: 'purple' | 'green' | 'blue' | 'orange'
}
