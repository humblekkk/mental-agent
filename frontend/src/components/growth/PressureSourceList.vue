<template>
  <BaseCard>
    <h2>长期压力来源</h2>
    <div v-for="source in sources" :key="source.name" class="source-row">
      <div class="source-meta">
        <span :class="source.tone">●</span>
        <strong>{{ source.name }}</strong>
        <em>{{ source.level }}</em>
      </div>
      <div class="bar"><i :class="source.tone" :style="{ width: `${source.score}%` }"></i></div>
    </div>
    <a>查看全部来源 ›</a>
  </BaseCard>
</template>

<script setup lang="ts">
import BaseCard from '../common/BaseCard.vue'
import type { PressureSource } from '../../types/pattern'

defineProps<{ sources: PressureSource[] }>()
</script>

<style scoped>
h2 {
  margin: 0 0 18px;
  font-size: 20px;
}

.source-row {
  margin: 15px 0;
}

.source-meta {
  display: grid;
  grid-template-columns: 24px 1fr auto;
  gap: 10px;
  align-items: center;
}

strong,
em,
a {
  font-size: 14px;
}

em {
  color: var(--muted);
  font-style: normal;
}

.bar {
  height: 6px;
  margin: 9px 0 0 34px;
  border-radius: 999px;
  background: #eeeef1;
  overflow: hidden;
}

.bar i {
  display: block;
  height: 100%;
  border-radius: inherit;
}

.purple {
  color: #8b7cf6;
  background: #8b7cf6;
}

.blue {
  color: #6399db;
  background: #6399db;
}

.green {
  color: #5bb392;
  background: #5bb392;
}

.orange {
  color: #f2a95f;
  background: #f2a95f;
}

a {
  color: var(--muted);
}
</style>
