<template>
  <div class="memory-filter">
    <div class="search-row">
      <div class="search-box">
        <span class="filter-icon">⌕</span>
        <input :value="keyword" placeholder="搜索记忆内容" @input="$emit('update:keyword', ($event.target as HTMLInputElement).value)" />
      </div>
      <button class="ghost-button"><span class="button-icon">▽</span>筛选</button>
    </div>
    <div class="tabs">
      <button
        v-for="item in filters"
        :key="item.value"
        :class="{ active: modelValue === item.value }"
        @click="$emit('update:modelValue', item.value)"
      >
        {{ item.label }}
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { MemoryFilterType } from '../../stores/memoryStore'

defineProps<{ modelValue: MemoryFilterType; keyword: string }>()
defineEmits<{ 'update:modelValue': [value: MemoryFilterType]; 'update:keyword': [value: string] }>()

const filters: { value: MemoryFilterType; label: string }[] = [
  { value: 'all', label: '全部' },
  { value: 'profile', label: '用户画像' },
  { value: 'preference', label: '用户偏好' },
  { value: 'experience', label: '重要经历' },
  { value: 'issue', label: '长期困扰' },
  { value: 'pattern', label: '情绪模式' }
]
</script>

<style scoped>
.search-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 14px;
}

.search-box {
  height: 46px;
  display: flex;
  align-items: center;
  gap: 12px;
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 0 16px;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
  transition: border-color 0.15s, box-shadow 0.15s;
}

.search-box:focus-within {
  border-color: rgba(139, 124, 246, 0.4);
  box-shadow: var(--shadow-sm), 0 0 0 3px rgba(139, 124, 246, 0.06);
}

.filter-icon,
.button-icon {
  width: 20px;
  height: 20px;
  flex: 0 0 20px;
  display: grid;
  place-items: center;
  color: var(--muted);
  font-size: 18px;
  line-height: 1;
}

input {
  width: 100%;
  border: 0;
  outline: 0;
  background: transparent;
  font-size: 14px;
}

input::placeholder {
  color: var(--weak);
}

.ghost-button {
  display: inline-flex;
  gap: 8px;
  align-items: center;
  height: 46px;
  font-size: 14px;
}

.tabs {
  margin-top: 16px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tabs button {
  border: 1px solid var(--border);
  border-radius: 12px;
  min-width: 72px;
  height: 38px;
  padding: 0 14px;
  background: var(--surface);
  color: var(--text);
  font-size: 14px;
  cursor: pointer;
  transition: all 0.15s;
}

.tabs button:hover {
  border-color: rgba(139, 124, 246, 0.3);
}

.tabs button.active {
  color: #fff;
  border-color: transparent;
  background: var(--primary);
  box-shadow: var(--shadow-purple);
}
</style>
