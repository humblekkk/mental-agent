import { request } from './request'

export interface FeedbackRequest {
  user_id: number
  conversation_id: number
  rating: number // +1 or -1
}

export interface FeedbackResponse {
  id: number
  user_id: number
  conversation_id: number
  rating: number
  created_at: string
}

export interface FeedbackSummary {
  total: number
  thumbs_up: number
  thumbs_down: number
  recent_low_rated: Array<{
    id: number
    conversation_id: number
    content_preview: string
    created_at: string
  }>
}

export function submitFeedback(payload: FeedbackRequest) {
  return request<FeedbackResponse>('/api/feedback', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function getFeedbackSummary(userId: number) {
  return request<FeedbackSummary>(`/api/feedback/summary?user_id=${userId}`)
}
