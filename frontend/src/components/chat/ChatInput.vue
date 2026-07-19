<template>
  <form class="chat-input" @submit.prevent="submit()">
    <textarea
      ref="textareaRef"
      v-model="draft"
      rows="2"
      :placeholder="listening ? '正在聆听...' : '想说点什么...'"
    />
    <div v-if="asrError" class="asr-error">{{ asrError }}</div>
    <div class="input-footer">
      <span class="voice-delay"><Timer /> {{ rhythmLabel }}</span>
      <div class="input-actions">
        <VoiceButton
          v-if="voice.asrEnabled"
          :listening="listening"
          :supported="asrSupported"
          @toggle="toggleVoice"
        />
        <button class="send-button" aria-label="发送">
          <Promotion />
        </button>
      </div>
    </div>
  </form>
</template>

<script setup lang="ts">
import { computed, ref, watch, nextTick } from 'vue'
import { Promotion, Timer } from '@element-plus/icons-vue'
import VoiceButton from './VoiceButton.vue'
import { useVoiceStore } from '../../stores/voiceStore'
import { useSpeechRecognition } from '../../composables/useSpeechRecognition'

const props = defineProps<{ delay: number }>()
const emit = defineEmits<{ send: [content: string, voiceInput: boolean] }>()

const voice = useVoiceStore()
const { isListening: listening, transcript, error: asrError, isSupported: asrSupported, start, stop } = useSpeechRecognition()

const draft = ref('')
const textareaRef = ref<HTMLTextAreaElement | null>(null)
const rhythmLabel = computed(() => props.delay <= 0.7 ? '及时回应' : props.delay >= 1.7 ? '舒缓节奏' : '自然节奏')

// ── Voice toggle ──

function toggleVoice() {
  if (listening.value) {
    stop()
  } else {
    start('zh-CN')
  }
}

// ── Watch ASR transcript → fill textarea ──

watch(transcript, (text) => {
  if (text) {
    draft.value = text
  }
})

// ── When recording stops with text → auto-send after short delay ──

watch(listening, (now, was) => {
  if (was && !now && transcript.value.trim()) {
    // Recording just ended with text — auto-send after brief pause
    setTimeout(() => {
      if (draft.value.trim()) {
        submit(true)
      }
    }, 600)
  }
})

// ── Submit ──

function submit(voiceInput = false) {
  const content = draft.value.trim()
  if (!content) return
  emit('send', content, voiceInput)
  draft.value = ''
  transcript.value = ''
  voice.clearAsr()
}
</script>

<style scoped>
.chat-input {
  border: 1px solid var(--border);
  border-radius: 20px;
  background: var(--surface);
  box-shadow: var(--shadow);
  padding: 12px 18px 10px;
  transition: border-color 0.15s, box-shadow 0.15s;
}

.chat-input:focus-within {
  border-color: rgba(139, 124, 246, 0.4);
  box-shadow: var(--shadow), 0 0 0 4px rgba(139, 124, 246, 0.06);
}

textarea {
  width: 100%;
  border: 0;
  outline: 0;
  resize: none;
  background: transparent;
  color: var(--text);
  font-size: 16px;
  line-height: 1.5;
}

textarea::placeholder {
  color: var(--weak);
}

.asr-error {
  color: #e85555;
  font-size: 12px;
  margin-top: 4px;
  padding: 2px 0;
}

.input-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  color: var(--muted);
  font-size: 12px;
  margin-top: 2px;
}

.voice-delay {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  white-space: nowrap;
}

.voice-delay :deep(svg) { width: 14px; height: 14px; }

.input-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

.send-button {
  width: 48px;
  height: 48px;
  border: 0;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: #fff;
  background: linear-gradient(135deg, #9a8cf7, var(--primary));
  box-shadow: var(--shadow-purple);
  cursor: pointer;
  transition: transform 0.15s, box-shadow 0.15s;
}

.send-button:hover {
  transform: scale(1.05);
  box-shadow: 0 16px 32px rgba(139, 124, 246, 0.28);
}

.send-button :deep(svg) { width: 20px; height: 20px; }

@media (max-width: 720px) {
  .chat-input { border-radius: 12px; padding: 9px 12px 8px; }
  textarea { font-size: 15px; }
  .send-button { width: 40px; height: 40px; }
  .input-actions { gap: 8px; }
}
</style>
