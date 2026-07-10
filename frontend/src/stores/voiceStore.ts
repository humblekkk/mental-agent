import { defineStore } from 'pinia'
import { ref } from 'vue'
import { fetchTTSAudio } from '../api/voice'
import { useChatStore } from './chatStore'

export const useVoiceStore = defineStore('voice', () => {
  // ── ASR state ──
  const isRecording = ref(false)
  const asrText = ref('')
  const asrError = ref<string | null>(null)
  const asrEnabled = ref(true)

  // ── TTS state ──
  const isPlaying = ref(false)
  const playingMessageId = ref<number | null>(null)
  const ttsEnabled = ref(true)
  const currentVoice = ref('zh-CN-XiaoxiaoNeural')

  // Singleton audio element
  let audioElement: HTMLAudioElement | null = null
  let delayTimer: ReturnType<typeof setTimeout> | null = null

  // ── ASR actions ──

  function setAsrResult(text: string) {
    asrText.value = text
  }

  function setAsrError(err: string) {
    asrError.value = err
  }

  function clearAsr() {
    asrText.value = ''
    asrError.value = null
  }

  function setRecording(active: boolean) {
    isRecording.value = active
  }

  function toggleAsr() {
    asrEnabled.value = !asrEnabled.value
    if (!asrEnabled.value && isRecording.value) {
      isRecording.value = false
    }
  }

  // ── TTS actions ──

  /**
   * Play TTS with dynamic rhythm delay and rate from the latest chat response.
   * The delay creates a natural pause before speaking, and the rate adjusts
   * speaking speed based on emotional context.
   */
  async function playSpeech(text: string, messageId?: number, delayMs?: number, rate?: string): Promise<void> {
    if (!ttsEnabled.value) return
    if (isPlaying.value) {
      stopSpeech()
    }

    // Use provided delay or fall back to chatStore's last rhythm delay
    const delay = delayMs ?? useChatStore().rhythmDelayMs ?? 1.2
    const ttsRate = rate ?? useChatStore().ttsRate ?? '+0%'

    try {
      isPlaying.value = true
      playingMessageId.value = messageId ?? null

      // Apply dynamic rhythm delay before fetching audio
      if (delay > 0) {
        await new Promise<void>(resolve => {
          delayTimer = setTimeout(resolve, delay * 1000)
        })
      }

      const blobUrl = await fetchTTSAudio({
        text,
        voice: currentVoice.value,
        rate: ttsRate,
      })

      audioElement = new Audio(blobUrl)

      audioElement.onended = () => cleanupPlayback(blobUrl)
      audioElement.onerror = () => cleanupPlayback(blobUrl)

      await audioElement.play()
    } catch {
      isPlaying.value = false
      playingMessageId.value = null
      audioElement = null
    }
  }

  function cleanupPlayback(blobUrl: string) {
    isPlaying.value = false
    playingMessageId.value = null
    URL.revokeObjectURL(blobUrl)
    audioElement = null
    if (delayTimer) {
      clearTimeout(delayTimer)
      delayTimer = null
    }
  }

  function stopSpeech() {
    if (delayTimer) {
      clearTimeout(delayTimer)
      delayTimer = null
    }
    if (audioElement) {
      audioElement.pause()
      if (audioElement.src) {
        URL.revokeObjectURL(audioElement.src)
      }
      audioElement = null
    }
    isPlaying.value = false
    playingMessageId.value = null
  }

  function toggleTts() {
    ttsEnabled.value = !ttsEnabled.value
    if (!ttsEnabled.value) stopSpeech()
  }

  return {
    // state
    isRecording, asrText, asrError, asrEnabled,
    isPlaying, playingMessageId, ttsEnabled,
    currentVoice,
    // actions
    setAsrResult, setAsrError, clearAsr, setRecording, toggleAsr,
    playSpeech, stopSpeech, toggleTts,
  }
})
