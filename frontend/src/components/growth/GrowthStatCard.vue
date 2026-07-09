<template>
  <article class="stat-card" :class="stat.tone">
    <div class="stat-icon">{{ icon }}</div>
    <div>
      <p>{{ stat.title }}</p>
      <strong>{{ stat.value }}</strong>
      <span>{{ stat.caption }}</span>
    </div>
  </article>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { GrowthStat } from '../../types/pattern'

const props = defineProps<{ stat: GrowthStat }>()
const icon = computed(() => ({ purple: '☻', blue: '▰', green: '◒', orange: '♡' })[props.stat.tone])
</script>

<style scoped>
.stat-card {
  min-height: 120px;
  border: 1px solid var(--border);
  border-radius: 20px;
  padding: 20px 22px;
  display: flex;
  align-items: center;
  gap: 16px;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
  transition: box-shadow 0.15s, transform 0.15s;
}

.stat-card:hover {
  box-shadow: var(--shadow);
  transform: translateY(-1px);
}

.stat-icon {
  width: 52px;
  height: 52px;
  border-radius: 16px;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 20px;
  flex-shrink: 0;
  box-shadow: 0 8px 20px rgba(80, 66, 120, 0.12);
}

.purple .stat-icon {
  background: linear-gradient(135deg, #b4aaf9, #7465e8);
}

.blue .stat-icon {
  background: linear-gradient(135deg, #a9d0f2, #6399db);
}

.green .stat-icon {
  background: linear-gradient(135deg, #a5dcc8, #5bb392);
}

.orange .stat-icon {
  background: linear-gradient(135deg, #ffd29b, #f2a95f);
}

p {
  margin: 0;
  color: var(--muted);
  font-size: 13px;
}

strong {
  display: block;
  margin: 4px 0;
  font-size: 30px;
  font-weight: 800;
  color: var(--text-heading);
  line-height: 1.1;
}

span {
  font-size: 12px;
  color: var(--muted);
}
</style>
