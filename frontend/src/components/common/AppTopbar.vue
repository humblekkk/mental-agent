<template>
  <div class="topbar">
    <span class="greeting">{{ greeting }}</span>
    <button class="plant-button" aria-label="陪伴状态">🪴</button>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useUserStore } from '../../stores/userStore'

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

.plant-button {
  width: 46px;
  height: 46px;
  border: 1px solid var(--border);
  border-radius: 50%;
  font-size: 22px;
  cursor: pointer;
  display: grid;
  place-items: center;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
  transition: box-shadow 0.15s;
}

.plant-button:hover {
  box-shadow: var(--shadow);
}
</style>
