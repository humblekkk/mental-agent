<template>
  <div class="topbar">
    <span class="greeting">{{ greeting }}</span>
    <span class="companion-status"><Connection /> 陪伴在线</span>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useUserStore } from '../../stores/userStore'
import { Connection } from '@element-plus/icons-vue'

const userStore = useUserStore()

const greeting = computed(() => {
  const hour = new Date().getHours()
  const name = userStore.currentUser?.nickname ?? '你'

  if (hour >= 6 && hour < 12) {
    return `☀️ 早上好，${name}`
  } else if (hour >= 12 && hour < 18) {
    return `🌤️ 下午好，${name}`
  } else {
    return `🌙 晚安，${name}`
  }
})
</script>

<style scoped>
.topbar {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}

.greeting {
  font-size: 15px;
  font-weight: 650;
  color: var(--muted);
}

.companion-status { display: inline-flex; align-items: center; gap: 6px; color: #2f7d69; font-size: 12px; font-weight: 650; }
.companion-status :deep(svg) { width: 16px; height: 16px; }

@media (max-width: 720px) {
  .topbar { margin-bottom: 8px; }
  .greeting { font-size: 13px; }
}
</style>
