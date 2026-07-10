import { request } from './request'

export interface LoginPayload {
  username: string
  password: string
}

export interface AuthUser {
  id: number
  user_id: number
  username: string
  nickname?: string
  avatar_url?: string
  token: string
}

export function login(payload: LoginPayload) {
  return request<AuthUser>('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify(payload)
  })
}

export function register(payload: LoginPayload & { nickname?: string }) {
  return request<AuthUser>('/api/auth/register', {
    method: 'POST',
    body: JSON.stringify(payload)
  })
}

export interface ProfileUpdatePayload {
  nickname?: string
  avatar_url?: string
}

export function updateProfile(payload: ProfileUpdatePayload) {
  return request<AuthUser>('/api/auth/profile', {
    method: 'PUT',
    body: JSON.stringify(payload)
  })
}
