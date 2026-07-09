<template>
  <aside v-if="memory" class="editor soft-card">
    <div class="editor-head">
      <h2>编辑记忆</h2>
      <button aria-label="关闭">×</button>
    </div>
    <BaseBadge :tone="memory.color">{{ memory.label }}</BaseBadge>
    <label>
      记忆内容
      <textarea v-model="draft.content" maxlength="200" />
      <span>{{ draft.content.length }}/200</span>
    </label>
    <label>
      补充说明（可选）
      <textarea v-model="draft.note" maxlength="300" />
      <span>{{ draft.note.length }}/300</span>
    </label>
    <div class="date-row">
      <div>📅 2024-05-20</div>
      <div>🕘 14:32</div>
    </div>
    <div>
      <strong>重要程度</strong>
      <p>重要程度越高，小陪会越优先参考这条记忆。</p>
      <input v-model="draft.importance" type="range" min="1" max="5" />
      <div class="scale"><span>低</span><span>中</span><span>高</span></div>
    </div>
    <div class="visibility">🔒 仅用于陪伴，不对外分享</div>
    <div class="editor-actions">
      <button class="ghost-button">取消</button>
      <button class="soft-button" @click="save">保存</button>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { reactive, watch } from 'vue'
import BaseBadge from '../common/BaseBadge.vue'
import type { MemoryItem } from '../../types/memory'

const props = defineProps<{ memory: MemoryItem | null }>()
const emit = defineEmits<{ save: [memory: MemoryItem] }>()
const draft = reactive<MemoryItem>({ ...(props.memory as MemoryItem) })

watch(
  () => props.memory,
  (value) => {
    if (value) Object.assign(draft, value)
  },
  { immediate: true }
)

function save() {
  emit('save', { ...draft })
}
</script>

<style scoped>
.editor {
  padding: 22px;
  min-width: 0;
  width: 380px;
  height: calc(100vh - 64px);
  max-height: 100%;
  overflow-y: auto;
  position: sticky;
  top: 32px;
  scrollbar-width: thin;
  scrollbar-color: rgba(139, 124, 246, 0.18) transparent;
}

.editor::-webkit-scrollbar {
  width: 6px;
}

.editor::-webkit-scrollbar-track {
  background: transparent;
}

.editor::-webkit-scrollbar-thumb {
  background: rgba(139, 124, 246, 0.18);
  border-radius: 999px;
}

.editor-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

h2 {
  margin: 0 0 16px;
  font-size: 20px;
}

.editor-head button {
  border: 0;
  background: transparent;
  font-size: 26px;
  color: var(--muted);
}

label {
  display: block;
  margin-top: 18px;
  font-weight: 650;
  font-size: 15px;
}

textarea {
  width: 100%;
  min-height: 96px;
  margin-top: 10px;
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 14px;
  resize: none;
  outline: none;
}

label span {
  display: block;
  text-align: right;
  color: var(--weak);
}

.date-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin: 18px 0;
}

.date-row div,
.visibility {
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 10px 12px;
  color: var(--muted);
  font-size: 14px;
}

p {
  color: var(--muted);
  margin: 8px 0;
  font-size: 14px;
}

input[type='range'] {
  width: 100%;
  accent-color: var(--primary);
}

.scale,
.editor-actions {
  display: flex;
  justify-content: space-between;
  gap: 16px;
}

.visibility {
  margin-top: 18px;
  color: #6755dc;
  background: rgba(139, 124, 246, 0.08);
}

.editor-actions {
  margin-top: 24px;
}

.editor-actions button {
  flex: 1;
}
</style>
