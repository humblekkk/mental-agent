<template>
  <aside class="reference-panel soft-card">
    <h3>本轮引用记忆</h3>
    <div v-for="item in memories" :key="item.id" class="memory-mini">
      <span class="mini-icon">✦</span>
      <div>
        <strong>{{ item.content }}</strong>
        <p v-if="item.retrieval_reason" class="reason">{{ item.retrieval_reason }}</p>
        <p v-if="item.note">{{ item.note }}</p>
        <span v-if="item.retrieval_score" class="score">
          相关度 {{ Math.round(item.retrieval_score * 100) }}%
        </span>
      </div>
    </div>
    <RouterLink to="/memory" class="view-all">查看全部记忆 ›</RouterLink>
  </aside>
</template>

<script setup lang="ts">
import type { MemoryReference } from '../../api/chat'

defineProps<{ memories: MemoryReference[] }>()
</script>

<style scoped>
.reference-panel {
  padding: 20px;
}

h3 {
  margin: 0 0 16px;
  font-size: 18px;
  font-weight: 700;
  color: var(--text-heading);
}

.memory-mini {
  display: flex;
  gap: 10px;
  padding: 14px;
  border-radius: 8px;
  background: rgba(139, 124, 246, 0.05);
  border: 1px solid rgba(139, 124, 246, 0.08);
  margin-bottom: 10px;
  transition: border-color 0.15s;
}

.memory-mini:hover {
  border-color: rgba(139, 124, 246, 0.2);
}

.mini-icon {
  width: 32px;
  height: 32px;
  display: grid;
  place-items: center;
  border-radius: 10px;
  color: #6755dc;
  background: rgba(139, 124, 246, 0.12);
  flex-shrink: 0;
  font-size: 14px;
}

.memory-mini strong {
  display: block;
  font-size: 14px;
  color: var(--text);
}

p {
  margin: 4px 0 0;
  color: var(--muted);
  line-height: 1.5;
  font-size: 13px;
}

.reason {
  color: #4f8c7b;
}

.score {
  display: inline-block;
  margin-top: 6px;
  color: var(--muted);
  font-size: 12px;
}

.view-all {
  display: inline-block;
  margin-top: 4px;
  color: var(--primary-strong);
  text-decoration: none;
  font-size: 14px;
  font-weight: 600;
}

.view-all:hover {
  text-decoration: underline;
}
</style>
