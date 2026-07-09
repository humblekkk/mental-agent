<template>
  <BaseCard class="topic-card">
    <h2>高频话题 <span>i</span></h2>
    <div class="cloud">
      <button v-for="topic in topics" :key="topic" :class="topic.length <= 2 ? 'large' : ''">{{ topic }}</button>
    </div>
    <p>点击词语，查看相关对话 ›</p>
  </BaseCard>
</template>

<script setup lang="ts">
import BaseCard from '../common/BaseCard.vue'

defineProps<{ topics: string[] }>()
</script>

<style scoped>
h2 {
  margin: 0 0 16px;
  font-size: 18px;
  font-weight: 700;
  color: var(--text-heading);
}

h2 span {
  color: var(--weak);
  font-size: 14px;
}

.cloud {
  min-height: 170px;
  display: flex;
  flex-wrap: wrap;
  align-content: center;
  justify-content: center;
  gap: 10px;
  padding: 8px 0;
}

button {
  border: 1px solid rgba(139, 124, 246, 0.12);
  border-radius: 12px;
  padding: 7px 14px;
  color: #6755dc;
  background: rgba(139, 124, 246, 0.08);
  font-weight: 650;
  font-size: 14px;
  cursor: pointer;
  transition: background 0.15s, transform 0.15s, border-color 0.15s;
}

button:hover {
  background: rgba(139, 124, 246, 0.16);
  border-color: rgba(139, 124, 246, 0.25);
  transform: translateY(-1px);
}

.large {
  font-size: 24px;
  padding: 9px 16px;
  font-weight: 750;
}

p {
  color: var(--muted);
  font-size: 13px;
  margin-top: 10px;
}
</style>
