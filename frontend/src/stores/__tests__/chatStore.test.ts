import { describe, it, expect, vi, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useChatStore } from '../chatStore'

// We mock the API module before importing so store actions use mocks.
vi.mock('../../api/chat', () => ({
  sendMessage: vi.fn(),
  getChatHistory: vi.fn(),
}))

// userStore is imported inside chatStore actions — mock it
vi.mock('../userStore', () => ({
  useUserStore: vi.fn(() => ({
    currentUser: { id: 1, username: 'demo', nickname: 'Demo', token: 'x' },
  })),
}))

import { sendMessage, getChatHistory } from '../../api/chat'

function createStore() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return useChatStore()
}

describe('chatStore', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('starts with empty messages', () => {
    const store = createStore()
    expect(store.messages).toHaveLength(0)
    expect(store.loading).toBe(false)
    expect(store.error).toBeNull()
  })

  it('loadHistory fetches and sets messages', async () => {
    vi.mocked(getChatHistory).mockResolvedValueOnce({
      code: 0, message: 'ok', data: { items: [{ id: 1, role: 'user', content: 'hi', time: 'now' }] },
    } as any)
    const store = createStore()
    await store.loadHistory()
    expect(store.messages).toHaveLength(1)
    expect(store.messages[0].content).toBe('hi')
  })

  it('loadHistory sets error on failure', async () => {
    vi.mocked(getChatHistory).mockRejectedValueOnce(new Error('Network error'))
    const store = createStore()
    await store.loadHistory()
    expect(store.error).toBe('Network error')
  })

  it('sendMockMessage keeps the user message without fabricating a reply on error', async () => {
    vi.mocked(sendMessage).mockRejectedValueOnce(new Error('fail'))
    const store = createStore()
    await store.sendMockMessage('hello')
    expect(store.messages[0].role).toBe('user')
    expect(store.messages[0].content).toBe('hello')
    expect(store.messages).toHaveLength(1)
    expect(store.error).toBe('fail')
    expect(store.currentDecision).toBeNull()
    expect(store.loading).toBe(false)
  })

  it('sendMockMessage replaces temp id with server messages', async () => {
    vi.mocked(sendMessage).mockResolvedValueOnce({
      code: 0, message: 'ok', data: {
        messages: [
          { id: 10, role: 'user', content: 'hello', time: 'now' },
          { id: 11, role: 'assistant', content: 'hi there', time: 'now' },
        ],
        emotion: 'calm',
        risk_level: 0,
        used_memories: [],
      },
    } as any)
    const store = createStore()
    await store.sendMockMessage('hello')
    expect(store.messages).toHaveLength(2)
    expect(store.messages[0].id).toBe(10)
    expect(store.messages[1].id).toBe(11)
    expect(store.currentEmotion).toBe('calm')
  })

  it('sendMockMessage ignores empty content', async () => {
    const store = createStore()
    await store.sendMockMessage('   ')
    expect(store.messages).toHaveLength(0)
    expect(store.loading).toBe(false)
  })
})
