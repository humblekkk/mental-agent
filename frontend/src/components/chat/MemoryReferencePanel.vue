<template>
  <aside class="reference-panel soft-card">
    <h3>本轮引用记忆</h3>
    <div v-for="item in memories" :key="item.id" class="memory-mini">
      <span class="mini-icon">✦</span>
      <div>
        <strong>{{ item.content }}</strong>
        <p>{{ item.note }}</p>
      </div>
    </div>
    <RouterLink to="/memory" class="view-all">查看全部记忆 ›</RouterLink>
  </aside>
</template>

<script setup lang="ts">
import type { MemoryItem } from '../../types/memory'

defineProps<{ memories: Pick<MemoryItem, 'id' | 'type' | 'content' | 'note'>[] }>()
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
  border-radius: 14px;
  background: linear-gradient(135deg, rgba(139, 124, 246, 0.06), rgba(244, 229, 212, 0.12));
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
