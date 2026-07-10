import { request } from './request'

export interface StylePreference {
  id: number
  category: string
  phrase: string
  count: number
  strength: number
  created_at: string
}

export interface StylePreferencesResponse {
  styles: StylePreference[]
  phrase_count: number
}

export function getStylePreferences(userId: number = 1) {
  return request<StylePreferencesResponse>(`/api/style/preferences?user_id=${userId}`)
}
