import { ref, onUnmounted } from 'vue'

// Browser SpeechRecognition types (not in standard TS lib)
interface SpeechRecognition extends EventTarget {
  lang: string
  interimResults: boolean
  continuous: boolean
  maxAlternatives: number
  onresult: ((event: SpeechRecognitionEvent) => void) | null
  onerror: ((event: SpeechRecognitionErrorEvent) => void) | null
  onend: (() => void) | null
  start(): void
  stop(): void
  abort(): void
}

interface SpeechRecognitionEvent extends Event {
  resultIndex: number
  results: SpeechRecognitionResultList
}

interface SpeechRecognitionErrorEvent extends Event {
  error: string
}

declare global {
  interface Window {
    SpeechRecognition: new () => SpeechRecognition
    webkitSpeechRecognition: new () => SpeechRecognition
  }
}

export function useSpeechRecognition() {
  const isListening = ref(false)
  const transcript = ref('')
  const error = ref<string | null>(null)
  const isSupported = ref(false)

  let recognition: SpeechRecognition | null = null

  const SpeechRecognitionCtor =
    window.SpeechRecognition || window.webkitSpeechRecognition
  isSupported.value = !!SpeechRecognitionCtor

  function start(lang = 'zh-CN') {
    if (!SpeechRecognitionCtor) {
      error.value = '您的浏览器不支持语音识别，请使用 Chrome 或 Edge'
      return
    }

    // Clean up any previous instance
    stop()

    recognition = new SpeechRecognitionCtor()
    recognition.lang = lang
    recognition.interimResults = true
    recognition.continuous = false
    recognition.maxAlternatives = 1

    transcript.value = ''
    error.value = null

    recognition.onresult = (event: SpeechRecognitionEvent) => {
      let interim = ''
      let final = ''
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const result = event.results[i]
        if (result.isFinal) {
          final += result[0].transcript
        } else {
          interim += result[0].transcript
        }
      }
      transcript.value = final || interim
    }

    recognition.onerror = (event: Event) => {
      const e = event as SpeechRecognitionErrorEvent
      if (e.error === 'no-speech') {
        error.value = '未检测到语音，请再试一次'
      } else if (e.error === 'aborted') {
        // User-initiated stop, not really an error
      } else {
        error.value = `语音识别错误: ${e.error}`
      }
      isListening.value = false
    }

    recognition.onend = () => {
      isListening.value = false
    }

    recognition.start()
    isListening.value = true
  }

  function stop() {
    if (recognition) {
      recognition.stop()
      recognition = null
    }
    isListening.value = false
  }

  function abort() {
    transcript.value = ''
    error.value = null
    if (recognition) {
      recognition.abort()
      recognition = null
    }
    isListening.value = false
  }

  onUnmounted(() => abort())

  return { isListening, transcript, error, isSupported, start, stop, abort }
}
