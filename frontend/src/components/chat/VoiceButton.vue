<template>
  <button
    class="voice-button"
    :class="{ active: listening, disabled: !supported }"
    :disabled="!supported"
    :aria-label="listening ? '停止录音' : '语音输入'"
    :title="!supported ? '您的浏览器不支持语音识别，请使用 Chrome 或 Edge' : listening ? '点击停止' : '点击开始语音输入'"
    @click.prevent="$emit('toggle')"
  >
    <span class="mic-icon">{{ listening ? '🔴' : '🎙' }}</span>
    <span v-if="listening" class="pulse-ring"></span>
  </button>
</template>

<script setup lang="ts">
defineProps<{ listening: boolean; supported: boolean }>()
defineEmits<{ toggle: [] }>()
</script>

<style scoped>
.voice-button {
  position: relative;
  width: 48px;
  height: 48px;
  border: 0;
  border-radius: 50%;
  color: #fff;
  background: linear-gradient(135deg, #cdc8fb, #8b7cf6);
  display: grid;
  place-items: center;
  box-shadow: var(--shadow-purple);
  cursor: pointer;
  transition: transform 0.15s, box-shadow 0.15s, background 0.3s;
}

.voice-button:hover:not(:disabled) {
  transform: scale(1.05);
}

.voice-button.active {
  background: linear-gradient(135deg, #f78b8b, #e85555);
  outline: 4px solid rgba(232, 85, 85, 0.15);
  box-shadow: 0 0 0 8px rgba(232, 85, 85, 0.08);
}

.voice-button.disabled {
  background: var(--border);
  cursor: not-allowed;
  box-shadow: none;
  opacity: 0.5;
}

.mic-icon {
  font-size: 20px;
  line-height: 1;
  z-index: 1;
}

.pulse-ring {
  position: absolute;
  inset: -6px;
  border-radius: 50%;
  border: 3px solid rgba(232, 85, 85, 0.5);
  animation: mic-pulse 1.2s ease-in-out infinite;
}

@keyframes mic-pulse {
  0%, 100% { transform: scale(1); opacity: 0.6; }
  50% { transform: scale(1.15); opacity: 0; }
}
</style>
