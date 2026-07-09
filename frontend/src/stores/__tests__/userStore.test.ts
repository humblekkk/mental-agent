import { describe, it, expect, vi } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useUserStore } from '../userStore'
import * as authApi from '../../api/auth'

vi.mock('../../api/auth', () => ({
  login: vi.fn(),
  register: vi.fn(),
}))

function createStore() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return useUserStore()
}

const fakeUser = {
  user_id: 1,
  id: 1,
  username: 'demo@example.com',
  nickname: 'demo',
  token: 'jwt-token-xxx',
}

describe('userStore', () => {
  it('starts logged out', () => {
    const store = createStore()
    expect(store.isLoggedIn).toBe(false)
    expect(store.currentUser).toBeNull()
    expect(store.token).toBeNull()
  })

  it('initFromStorage restores session from localStorage', () => {
    localStorage.setItem('token', 'stored-token')
    localStorage.setItem('user', JSON.stringify(fakeUser))
    const store = createStore()
    store.initFromStorage()
    expect(store.isLoggedIn).toBe(true)
    expect(store.token).toBe('stored-token')
    expect(store.currentUser?.username).toBe('demo@example.com')
  })

  it('initFromStorage clears on corrupt data', () => {
    localStorage.setItem('token', 'bad')
    localStorage.setItem('user', 'not-json')
    const store = createStore()
    store.initFromStorage()
    expect(store.isLoggedIn).toBe(false)
  })

  it('login calls API and persists session', async () => {
    vi.mocked(authApi.login).mockResolvedValueOnce({
      code: 0, message: 'ok', data: fakeUser,
    } as any)
    const store = createStore()
    await store.login('demo@example.com', 'demo')
    expect(store.isLoggedIn).toBe(true)
    expect(store.token).toBe('jwt-token-xxx')
    expect(localStorage.getItem('token')).toBe('jwt-token-xxx')
    expect(localStorage.getItem('user')).toBeTruthy()
  })

  it('login throws on API error', async () => {
    vi.mocked(authApi.login).mockRejectedValueOnce(new Error('Invalid credentials'))
    const store = createStore()
    await expect(store.login('bad', 'wrong')).rejects.toThrow('Invalid credentials')
    expect(store.isLoggedIn).toBe(false)
  })

  it('register calls API and persists session', async () => {
    vi.mocked(authApi.register).mockResolvedValueOnce({
      code: 0, message: 'ok', data: fakeUser,
    } as any)
    const store = createStore()
    await store.register('newuser', 'pass123', 'NewUser')
    expect(store.isLoggedIn).toBe(true)
    expect(store.token).toBe('jwt-token-xxx')
  })

  it('logout clears session and redirects', () => {
    // mock window.location
    const originalLocation = window.location
    Object.defineProperty(window, 'location', {
      value: { href: '' },
      writable: true,
    })
    localStorage.setItem('token', 'x')
    localStorage.setItem('user', JSON.stringify(fakeUser))
    const store = createStore()
    store.isLoggedIn = true
    store.token = 'x'
    store.logout()
    expect(store.isLoggedIn).toBe(false)
    expect(store.token).toBeNull()
    expect(localStorage.getItem('token')).toBeNull()
    Object.defineProperty(window, 'location', { value: originalLocation })
  })
})
