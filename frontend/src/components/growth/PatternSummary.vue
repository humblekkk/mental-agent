<template>
  <BaseCard>
    <h2>情绪模式摘要</h2>
    <div v-for="item in items" :key="item" class="summary-row">
      <span>◌</span>
      <p>{{ item }}</p>
    </div>
    <a>查看详情 ›</a>
  </BaseCard>
</template>

<script setup lang="ts">
import BaseCard from '../common/BaseCard.vue'

defineProps<{ items: string[] }>()
</script>

<style scoped>
h2 {
  margin: 0 0 18px;
  font-size: 20px;
}

.summary-row {
  display: grid;
  grid-template-columns: 36px 1fr;
  gap: 12px;
  align-items: start;
  margin: 14px 0;
}

span {
  width: 34px;
  height: 34px;
  display: grid;
  place-items: center;
  color: #8b7cf6;
  border-radius: 50%;
  background: rgba(139, 124, 246, 0.12);
}

p {
  margin: 0;
  line-height: 1.6;
  font-size: 14px;
}

a {
  color: var(--muted);
  font-size: 14px;
}
</style>
