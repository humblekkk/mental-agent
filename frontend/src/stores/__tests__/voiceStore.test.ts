import { describe, it, expect, vi, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useVoiceStore } from '../voiceStore'

vi.mock('../../api/voice', () => ({
  fetchTTSAudio: vi.fn(),
}))

vi.mock('../chatStore', () => ({
  useChatStore: vi.fn(() => ({
    rhythmDelayMs: 1.2,
    ttsRate: '+0%',
  })),
}))

import { fetchTTSAudio } from '../../api/voice'

function createStore() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return useVoiceStore()
}

describe('voiceStore', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('starts with default state', () => {
    const store = createStore()
    expect(store.isRecording).toBe(false)
    expect(store.isPlaying).toBe(false)
    expect(store.asrEnabled).toBe(true)
    expect(store.ttsEnabled).toBe(true)
    expect(store.currentVoice).toBe('zh-CN-XiaoxiaoNeural')
  })

  it('toggleAsr flips enabled state', () => {
    const store = createStore()
    store.toggleAsr()
    expect(store.asrEnabled).toBe(false)
    store.toggleAsr()
    expect(store.asrEnabled).toBe(true)
  })

  it('toggleAsr stops recording when disabled while recording', () => {
    const store = createStore()
    store.isRecording = true
    store.toggleAsr()
    expect(store.asrEnabled).toBe(false)
    expect(store.isRecording).toBe(false)
  })

  it('toggleTts flips enabled state', () => {
    const store = createStore()
    store.toggleTts()
    expect(store.ttsEnabled).toBe(false)
    store.toggleTts()
    expect(store.ttsEnabled).toBe(true)
  })

  it('setRecording updates state', () => {
    const store = createStore()
    store.setRecording(true)
    expect(store.isRecording).toBe(true)
  })

  it('setAsrResult and clearAsr', () => {
    const store = createStore()
    store.setAsrResult('hello')
    expect(store.asrText).toBe('hello')
    store.clearAsr()
    expect(store.asrText).toBe('')
  })

  it('playSpeech does nothing when tts disabled', async () => {
    const store = createStore()
    store.ttsEnabled = false
    await store.playSpeech('test')
    expect(fetchTTSAudio).not.toHaveBeenCalled()
  })

  it('playSpeech fetches audio and sets playing state', async () => {
    vi.useFakeTimers()
    const blobUrl = 'blob:test-tts'
    vi.mocked(fetchTTSAudio).mockResolvedValueOnce(blobUrl)

    // Mock Audio constructor — jsdom has a real Audio, so spy on it
    const playSpy = vi.fn().mockResolvedValue(undefined)
    const originalAudio = globalThis.Audio
    const MockAudio = vi.fn(function (this: any, _url?: string) {
      this.play = playSpy
      this.pause = vi.fn()
      this.src = ''
      this.onended = null
      this.onerror = null
    }) as any
    globalThis.Audio = MockAudio

    try {
      const store = createStore()
      const playPromise = store.playSpeech('你好', 1)

      expect(store.isPlaying).toBe(true)
      expect(store.playingMessageId).toBe(1)
      // fetchTTSAudio not called yet — delay hasn't elapsed
      expect(fetchTTSAudio).not.toHaveBeenCalled()

      // Advance past the rhythm delay (1.2s default)
      await vi.advanceTimersByTimeAsync(1500)

      expect(fetchTTSAudio).toHaveBeenCalledWith({ text: '你好', voice: 'zh-CN-XiaoxiaoNeural', rate: '+0%' })

      await playPromise
      expect(playSpy).toHaveBeenCalled()
    } finally {
      globalThis.Audio = originalAudio
      vi.useRealTimers()
    }
  })

  it('stopSpeech pauses audio and resets state', () => {
    const store = createStore()
    store.isPlaying = true
    store.playingMessageId = 5
    store.stopSpeech()
    expect(store.isPlaying).toBe(false)
    expect(store.playingMessageId).toBeNull()
  })
})
