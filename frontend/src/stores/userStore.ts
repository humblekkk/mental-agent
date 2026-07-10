import { defineStore } from 'pinia'
import { login as loginApi, register as registerApi, updateProfile as updateProfileApi, type AuthUser } from '../api/auth'

export interface UserInfo {
  id: number
  username: string
  nickname: string
  token: string
}

export const useUserStore = defineStore('user', {
  state: () => ({
    currentUser: null as UserInfo | null,
    isLoggedIn: false,
    token: null as string | null,
  }),

  actions: {
    /** Try to restore session from localStorage on app init */
    initFromStorage() {
      const token = localStorage.getItem('token')
      const user = localStorage.getItem('user')
      if (token && user) {
        try {
          this.currentUser = JSON.parse(user)
          this.token = token
          this.isLoggedIn = true
        } catch {
          this.clearSession()
        }
      }
    },

    async login(username: string, password: string) {
      const response = await loginApi({ username, password })
      const data = response.data
      const user: UserInfo = {
        id: data.user_id ?? data.id,
        username: data.username,
        nickname: data.nickname ?? data.username,
        token: data.token,
      }
      this.currentUser = user
      this.token = data.token
      this.isLoggedIn = true
      localStorage.setItem('token', data.token)
      localStorage.setItem('user', JSON.stringify(user))
    },

    async register(username: string, password: string, nickname: string) {
      const response = await registerApi({ username, password, nickname })
      const data = response.data
      const user: UserInfo = {
        id: data.user_id ?? data.id,
        username: data.username,
        nickname: data.nickname ?? data.username,
        token: data.token,
      }
      this.currentUser = user
      this.token = data.token
      this.isLoggedIn = true
      localStorage.setItem('token', data.token)
      localStorage.setItem('user', JSON.stringify(user))
    },

    logout() {
      this.clearSession()
      window.location.href = '/login'
    },

    async updateNickname(nickname: string) {
      if (!this.currentUser) return
      const response = await updateProfileApi({ nickname })
      const data = response.data
      this.currentUser.nickname = data.nickname ?? data.username
      localStorage.setItem('user', JSON.stringify(this.currentUser))
    },

    clearSession() {
      this.currentUser = null
      this.token = null
      this.isLoggedIn = false
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    },
  },
})
