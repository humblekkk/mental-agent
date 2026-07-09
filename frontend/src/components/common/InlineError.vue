<template>
  <div v-if="message" class="inline-error">
    <span class="error-icon">⚠️</span>
    <span class="error-text">{{ message }}</span>
    <button v-if="retry" class="error-retry" @click="retry">重试</button>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  message: string
  retry?: () => void
}>()
</script>

<style scoped>
.inline-error {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  margin: 12px 0;
  border: 1px solid #fecaca;
  border-radius: 12px;
  background: #fef2f2;
  color: #dc2626;
  font-size: 14px;
  line-height: 1.5;
}

.error-icon {
  flex-shrink: 0;
  font-size: 16px;
}

.error-text {
  flex: 1;
  min-width: 0;
}

.error-retry {
  flex-shrink: 0;
  padding: 6px 16px;
  border: 1px solid #dc2626;
  border-radius: 8px;
  background: transparent;
  color: #dc2626;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
}

.error-retry:hover {
  background: #dc2626;
  color: #fff;
}
</style>
