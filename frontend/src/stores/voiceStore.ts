import { defineStore } from 'pinia'
import { ref } from 'vue'
import { fetchTTSAudio } from '../api/voice'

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
  const playbackDelay = ref(1000)

  // Singleton audio element
  let audioElement: HTMLAudioElement | null = null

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

  async function playSpeech(text: string, messageId?: number): Promise<void> {
    if (!ttsEnabled.value) return
    if (isPlaying.value) {
      stopSpeech()
    }

    try {
      isPlaying.value = true
      playingMessageId.value = messageId ?? null

      const blobUrl = await fetchTTSAudio({
        text,
        voice: currentVoice.value,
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
  }

  function stopSpeech() {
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
    currentVoice, playbackDelay,
    // actions
    setAsrResult, setAsrError, clearAsr, setRecording, toggleAsr,
    playSpeech, stopSpeech, toggleTts,
  }
})
