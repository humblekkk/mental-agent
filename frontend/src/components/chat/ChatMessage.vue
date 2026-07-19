<template>
  <div class="message-row" :class="[message.role, { light: message.light }]">
    <div v-if="message.role === 'assistant'" class="avatar">小</div>
    <div class="message-stack">
      <span class="time">{{ message.time }}</span>
      <div class="bubble-row">
        <div class="bubble">{{ message.content }}</div>
      </div>
      <div v-if="message.role === 'assistant'" class="message-actions">
          <button
            class="feedback-btn"
            :class="{ active: rated === 1 }"
            :aria-label="rated === 1 ? '已点赞' : '点赞'"
            :title="rated === 1 ? '已点赞' : '回复有帮助'"
            @click.stop="emit('rate', message.id, rated === 1 ? 0 : 1)"
          ><CircleCheck /></button>
          <button
            class="feedback-btn"
            :class="{ active: rated === -1 }"
            :aria-label="rated === -1 ? '已点踩' : '点踩'"
            :title="rated === -1 ? '已点踩' : '回复不够好'"
            @click.stop="handleDislike"
          ><CircleClose /></button>
        <button
          v-if="voice.ttsEnabled"
          class="play-button"
          :class="{ playing: voice.isPlaying && voice.playingMessageId === message.id }"
          :aria-label="voice.isPlaying && voice.playingMessageId === message.id ? '播放中...' : '播放语音'"
          :title="voice.isPlaying && voice.playingMessageId === message.id ? '播放中...' : '点击播放语音'"
          @click.stop="handlePlay(message)"
        >
          <VideoPause v-if="voice.isPlaying && voice.playingMessageId === message.id" />
          <VideoPlay v-else />
        </button>
      </div>
      <div v-if="showReasons" class="reason-menu" role="menu" aria-label="选择回复问题">
        <button
          v-for="option in reasonOptions"
          :key="option.value"
          type="button"
          role="menuitem"
          @click="selectReason(option.value)"
        >{{ option.label }}</button>
      </div>
    </div>
    <div v-if="message.role === 'user'" class="avatar user-avatar">你</div>
  </div>
</template>

<script setup lang="ts">
import type { ChatMessage } from '../../types/chat'
import { useVoiceStore } from '../../stores/voiceStore'
import { useChatStore } from '../../stores/chatStore'
import { ref } from 'vue'
import type { FeedbackReason } from '../../api/feedback'
import { CircleCheck, CircleClose, VideoPause, VideoPlay } from '@element-plus/icons-vue'

const props = defineProps<{
  message: ChatMessage
  rated?: number
}>()

const emit = defineEmits<{
  rate: [messageId: number, rating: number, reason?: FeedbackReason]
}>()

const showReasons = ref(false)
const reasonOptions: Array<{ value: FeedbackReason; label: string }> = [
  { value: 'missed_point', label: '没抓住重点' },
  { value: 'too_preachy', label: '太像说教' },
  { value: 'too_many_questions', label: '追问太多' },
  { value: 'too_template', label: '表达太模板化' },
  { value: 'too_long', label: '回复太长' },
  { value: 'memory_not_wanted', label: '不想引用记忆' },
]

const voice = useVoiceStore()
const chat = useChatStore()

function handleDislike() {
  if (props.rated === -1) {
    showReasons.value = false
    emit('rate', props.message.id, 0)
  } else {
    showReasons.value = !showReasons.value
  }
}

function selectReason(reason: FeedbackReason) {
  showReasons.value = false
  emit('rate', props.message.id, -1, reason)
}

function handlePlay(message: ChatMessage) {
  if (voice.isPlaying && voice.playingMessageId === message.id) {
    voice.stopSpeech()
  } else {
    voice.playSpeech(message.content, message.id, chat.rhythmDelayMs, chat.ttsRate)
  }
}
</script>

<style scoped>
.message-row {
  display: flex;
  align-items: flex-end;
  gap: 10px;
  margin: 10px 0;
  content-visibility: auto;
  contain-intrinsic-size: auto 100px;
}

.message-row.user {
  justify-content: flex-end;
}

.avatar {
  width: 36px;
  height: 36px;
  flex: 0 0 36px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 15px;
  font-weight: 800;
  background: radial-gradient(circle at 35% 20%, #ead5c9, #8b7cf6);
  box-shadow: 0 4px 12px rgba(139, 124, 246, 0.2);
}

.user-avatar {
  background: linear-gradient(135deg, #a9d0f2, #6399db);
  box-shadow: 0 4px 12px rgba(99, 153, 219, 0.2);
}

.message-stack {
  max-width: min(640px, 78%);
}

.time {
  display: block;
  color: var(--weak);
  font-size: 12px;
  margin: 0 0 4px;
}

.user .time {
  text-align: right;
}

.bubble-row {
  display: flex;
}

.message-actions {
  min-height: 30px;
  display: flex;
  align-items: center;
  gap: 4px;
  margin-top: 4px;
}

.reason-menu {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}

.reason-menu button {
  padding: 5px 9px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: var(--surface);
  color: var(--muted);
  font-size: 12px;
  cursor: pointer;
}

.reason-menu button:hover {
  border-color: var(--primary);
  color: var(--primary);
}

.bubble {
  padding: 12px 18px;
  border-radius: 18px;
  background: var(--surface);
  border: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
  font-size: 15px;
  line-height: 1.7;
  color: var(--text);
  flex: 1;
}

.user .bubble {
  background: linear-gradient(135deg, #e8f2ff, #dce9fa);
  border-color: #d0e2f8;
  border-bottom-right-radius: 6px;
}

.assistant .bubble {
  border-bottom-left-radius: 6px;
}

.light .bubble {
  padding: 10px 16px;
  font-size: 14px;
  background: rgba(139, 124, 246, 0.04);
  border-color: rgba(139, 124, 246, 0.1);
}

.feedback-btn {
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  border: 0;
  border-radius: 50%;
  background: transparent;
  display: grid;
  place-items: center;
  cursor: pointer;
  transition: transform 0.15s, opacity 0.15s;
  opacity: 0.45;
  line-height: 1;
}

.feedback-btn :deep(svg) { width: 16px; height: 16px; }

.feedback-btn:hover {
  transform: scale(1.15);
  opacity: 0.85;
}

.feedback-btn.active {
  opacity: 1;
  background: rgba(139, 124, 246, 0.12);
}

.play-button {
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  border: 0;
  border-radius: 50%;
  background: linear-gradient(135deg, #c4b5fd, #a78bfa);
  color: #fff;
  display: grid;
  place-items: center;
  cursor: pointer;
  transition: transform 0.15s, box-shadow 0.15s;
  box-shadow: 0 2px 8px rgba(139, 124, 246, 0.2);
}

.play-button:hover {
  transform: scale(1.1);
}

.play-button.playing {
  background: linear-gradient(135deg, #f59e0b, #d97706);
  box-shadow: 0 2px 12px rgba(245, 158, 11, 0.35);
  animation: play-pulse 0.8s ease-in-out infinite;
}

.play-button span {
  line-height: 1;
}

.play-button :deep(svg) { width: 15px; height: 15px; }

@media (max-width: 720px) {
  .message-row { gap: 7px; }
  .avatar { width: 30px; height: 30px; flex-basis: 30px; font-size: 13px; }
  .message-stack { max-width: calc(100% - 38px); }
  .bubble { padding: 10px 13px; font-size: 14px; }
  .reason-menu { max-width: 100%; }
}

@keyframes play-pulse {
  0%, 100% { box-shadow: 0 2px 12px rgba(245, 158, 11, 0.35); }
  50% { box-shadow: 0 4px 20px rgba(245, 158, 11, 0.55); }
}
</style>
