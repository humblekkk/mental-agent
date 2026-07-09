<template>
  <BaseCard>
    <h2>🌱 正向变化</h2>
    <div v-for="(item, index) in items" :key="item" class="positive-row">
      <span>{{ icons[index] }}</span>
      <p>{{ item }}</p>
    </div>
    <a>查看更多成长 ›</a>
  </BaseCard>
</template>

<script setup lang="ts">
import BaseCard from '../common/BaseCard.vue'

defineProps<{ items: string[] }>()
const icons = ['♡', '☆', '◷']
</script>

<style scoped>
h2 {
  margin: 0 0 18px;
  font-size: 20px;
}

.positive-row {
  display: grid;
  grid-template-columns: 36px 1fr;
  gap: 12px;
  align-items: center;
  margin: 12px 0;
  border-radius: 12px;
  padding: 12px;
  background: linear-gradient(90deg, rgba(244, 229, 212, 0.45), rgba(255, 255, 255, 0.62));
}

span {
  width: 32px;
  height: 32px;
  display: grid;
  place-items: center;
  color: #f2a95f;
  border-radius: 50%;
  background: #fff;
}

p {
  margin: 0;
  line-height: 1.55;
  font-size: 14px;
}

a {
  color: var(--muted);
  font-size: 14px;
}
</style>
