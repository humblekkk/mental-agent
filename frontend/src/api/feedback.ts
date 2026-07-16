import { request } from './request'

export interface FeedbackRequest {
  conversation_id: number
  rating: number // +1 or -1
  reason?: FeedbackReason
}

export type FeedbackReason =
  | 'too_preachy'
  | 'too_template'
  | 'too_many_questions'
  | 'missed_point'
  | 'memory_not_wanted'
  | 'too_long'

export interface AgentPreferences {
  preferred_length: string
  advice_tendency: string
  question_frequency: string
  memory_reference: string
  variation_level: string
  strategy_weights: Record<string, number>
  positive_feedback_count: number
  negative_feedback_count: number
  updated_at: string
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

export function getFeedbackSummary() {
  return request<FeedbackSummary>('/api/feedback/summary')
}

export function getAgentPreferences() {
  return request<AgentPreferences>('/api/feedback/preferences')
}

export function resetAgentPreferences() {
  return request<AgentPreferences>('/api/feedback/preferences', { method: 'DELETE' })
}
