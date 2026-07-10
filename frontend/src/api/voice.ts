import { request } from './request'

export interface VoiceOption {
  id: string
  name: string
  gender: string
  style: string
}

export interface TTSRequest {
  text: string
  voice?: string
  rate?: string
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'

export function getVoices() {
  return request<VoiceOption[]>('/api/voice/voices')
}

/**
 * Fetch TTS audio as a Blob URL.
 * Bypasses the request() helper because the TTS endpoint returns
 * binary audio/mpeg, not JSON.
 */
export async function fetchTTSAudio(payload: TTSRequest): Promise<string> {
  const token = localStorage.getItem('token')
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE_URL}/api/voice/tts`, {
    method: 'POST',
    headers,
    body: JSON.stringify({
      text: payload.text,
      voice: payload.voice,
      rate: payload.rate ?? '+0%',
    }),
  })

  if (!response.ok) {
    throw new Error(`TTS request failed: ${response.status}`)
  }

  const blob = await response.blob()
  return URL.createObjectURL(blob)
}
