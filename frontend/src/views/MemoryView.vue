<template>
  <AppLayout>
    <section class="memory-page">
      <div class="memory-grid">
        <section class="memory-list">
          <MemoryFilter v-model="memoryStore.filterType" v-model:keyword="memoryStore.keyword" />
          <div class="privacy-note">☻ 你可以随时修改或删除系统记住的内容，小陪会更好地理解你、陪伴你。<button>×</button></div>
          <LoadingState v-if="memoryStore.loading" />
          <InlineError
            v-if="!memoryStore.loading && memoryStore.error"
            :message="memoryStore.error"
            :retry="() => memoryStore.loadMemories()"
          />
          <EmptyState
            v-if="!memoryStore.loading && !memoryStore.error && memoryStore.filteredMemories.length === 0"
            icon="🧠"
            title="还没有记忆"
            description="继续和小陪聊天，系统会自动帮你记录重要的信息"
          />
          <div v-if="memoryStore.filteredMemories.length > 0" class="cards-grid">
            <MemoryCard
              v-for="item in memoryStore.filteredMemories"
              :key="item.id"
              :memory="item"
              :selected="item.id === memoryStore.editingMemory?.id"
              @edit="memoryStore.setEditing"
              @delete="memoryStore.removeMemory"
            />
          </div>
          <p class="bottom-note">🔒 这些记忆仅用于提供更好的陪伴体验，不会对外分享</p>
        </section>
        <MemoryEditorDrawer :memory="memoryStore.editingMemory" @save="saveMemory" />
      </div>
    </section>
  </AppLayout>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import AppLayout from '../layouts/AppLayout.vue'
import MemoryCard from '../components/memory/MemoryCard.vue'
import MemoryEditorDrawer from '../components/memory/MemoryEditorDrawer.vue'
import MemoryFilter from '../components/memory/MemoryFilter.vue'
import EmptyState from '../components/common/EmptyState.vue'
import InlineError from '../components/common/InlineError.vue'
import LoadingState from '../components/common/LoadingState.vue'
import { useMemoryStore } from '../stores/memoryStore'
import type { MemoryItem } from '../types/memory'

const memoryStore = useMemoryStore()

onMounted(() => {
  memoryStore.loadMemories()
})

async function saveMemory(memory: MemoryItem) {
  memoryStore.editingMemory = memory
  await memoryStore.saveEditing()
}
</script>

<style scoped>
.memory-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 380px;
  gap: 24px;
  margin-top: 28px;
  max-width: 1200px;
  min-height: 0;
  flex: 1;
  overflow: hidden;
}

.memory-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.memory-list {
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  padding-right: 4px;
  scrollbar-width: thin;
  scrollbar-color: rgba(139, 124, 246, 0.18) transparent;
}

.memory-list::-webkit-scrollbar {
  width: 6px;
}

.memory-list::-webkit-scrollbar-track {
  background: transparent;
}

.memory-list::-webkit-scrollbar-thumb {
  background: rgba(139, 124, 246, 0.18);
  border-radius: 999px;
}

.privacy-note {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin: 22px 0;
  padding: 14px 18px;
  border: 1px solid rgba(244, 229, 212, 0.86);
  border-radius: 16px;
  background: rgba(255, 250, 243, 0.82);
  color: var(--muted);
  font-size: 14px;
}

.privacy-note button {
  border: 0;
  background: transparent;
  color: var(--muted);
  font-size: 22px;
}

.cards-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
}

.bottom-note {
  text-align: center;
  color: var(--weak);
  margin: 22px 0 0;
  font-size: 14px;
}

@media (max-width: 1180px) {
  .memory-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 720px) {
  .cards-grid {
    grid-template-columns: 1fr;
  }
}
</style>
