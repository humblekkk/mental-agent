import { vi, beforeEach } from 'vitest'

// Mock localStorage
const storage: Record<string, string> = {}
vi.stubGlobal('localStorage', {
  getItem: (key: string) => storage[key] ?? null,
  setItem: (key: string, value: string) => { storage[key] = value },
  removeItem: (key: string) => { delete storage[key] },
  clear: () => { Object.keys(storage).forEach(k => delete storage[k]) },
  get length() { return Object.keys(storage).length },
  key: (i: number) => Object.keys(storage)[i] ?? null,
})

// Reset storage between tests
beforeEach(() => {
  Object.keys(storage).forEach(k => delete storage[k])
})

// Suppress Vue console warnings in tests
vi.spyOn(console, 'warn').mockImplementation(() => {})
