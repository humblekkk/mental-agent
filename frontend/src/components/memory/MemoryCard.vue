<template>
  <article class="memory-card" :class="{ selected }">
    <div class="card-head">
      <BaseBadge :tone="memory.color">{{ memory.label }}</BaseBadge>
      <span v-if="selected" class="check">✓</span>
    </div>
    <h3>{{ memory.content }}</h3>
    <p>更新时间：{{ memory.updatedAt }}</p>
    <div class="memory-meta">
      <span>记忆强度 {{ Math.round((memory.confidence ?? 0) * 100) }}%</span>
      <span>已引用 {{ memory.accessCount ?? 0 }} 次</span>
    </div>
    <div class="card-actions">
      <button><ViewIcon :size="15" />查看</button>
      <button @click="$emit('edit', memory)"><EditPen :size="15" />编辑</button>
      <button class="delete" @click="$emit('delete', memory.id)"><Delete :size="15" />删除</button>
    </div>
  </article>
</template>

<script setup lang="ts">
import { Delete, EditPen, View as ViewIcon } from '@element-plus/icons-vue'
import BaseBadge from '../common/BaseBadge.vue'
import type { MemoryItem } from '../../types/memory'

defineProps<{ memory: MemoryItem; selected: boolean }>()
defineEmits<{ edit: [memory: MemoryItem]; delete: [id: number] }>()
</script>

<style scoped>
.memory-card {
  border: 1px solid var(--border);
  border-radius: 18px;
  background: var(--surface);
  min-height: 188px;
  display: flex;
  flex-direction: column;
  box-shadow: var(--shadow-sm);
  overflow: hidden;
  transition: border-color 0.15s, box-shadow 0.15s, transform 0.15s;
}

.memory-card:hover {
  border-color: rgba(139, 124, 246, 0.25);
  box-shadow: var(--shadow);
  transform: translateY(-2px);
}

.memory-card.selected {
  border-color: var(--primary);
  box-shadow: 0 12px 36px rgba(139, 124, 246, 0.14);
}

.card-head {
  padding: 16px 18px 2px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.check {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 12px;
  background: var(--primary);
}

h3 {
  margin: 12px 18px 8px;
  font-size: 17px;
  font-weight: 700;
  color: var(--text-heading);
  line-height: 1.4;
}

p {
  margin: 0 18px 10px;
  color: var(--muted);
  font-size: 13px;
}

.card-actions {
  margin-top: auto;
  border-top: 1px solid var(--border);
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  min-height: 44px;
}

.memory-meta {
  display: flex;
  gap: 12px;
  margin: 0 18px 12px;
  color: var(--muted);
  font-size: 12px;
}

.card-actions button {
  min-height: 44px;
  border: 0;
  background: transparent;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  color: var(--text);
  font-size: 13px;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
}

.card-actions button:hover {
  background: rgba(139, 124, 246, 0.06);
  color: var(--primary-strong);
}

button :deep(svg) {
  width: 15px;
  height: 15px;
  flex: 0 0 15px;
  display: block;
}

.delete {
  color: #e05555 !important;
}

.delete:hover {
  background: rgba(239, 68, 68, 0.06) !important;
  color: #ef4444 !important;
}
</style>
