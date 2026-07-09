<template>
  <div class="metric-pill">
    <span class="round purple">☺</span>
    <strong>当前情绪：</strong>
    <b>{{ emotion }}</b>
  </div>
</template>

<script setup lang="ts">
defineProps<{ emotion: string }>()
</script>

<style scoped>
.metric-pill {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 20px;
  font-size: 15px;
}

.round {
  width: 38px;
  height: 38px;
  display: grid;
  place-items: center;
  border-radius: 12px;
  color: white;
  font-weight: 800;
  font-size: 16px;
  box-shadow: 0 6px 16px rgba(139, 124, 246, 0.2);
}

.purple {
  background: linear-gradient(135deg, #a39af8, #7465e8);
}

strong {
  color: var(--muted);
  font-weight: 500;
}

b {
  color: #6755dc;
  font-size: 17px;
}
</style>
