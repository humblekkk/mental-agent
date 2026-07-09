<template>
  <div class="metric-pill risk">
    <span class="round green">◆</span>
    <strong>风险等级：</strong>
    <b>Level {{ level }}</b>
    <span class="info">i</span>
  </div>
</template>

<script setup lang="ts">
defineProps<{ level: number }>()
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
  font-size: 17px;
  background: linear-gradient(135deg, #7ecdbd, #3ca79c);
  box-shadow: 0 6px 16px rgba(60, 167, 156, 0.2);
}

strong {
  color: var(--muted);
  font-weight: 500;
}

b {
  color: #3ca79c;
  font-size: 17px;
}

.info {
  width: 18px;
  height: 18px;
  border: 1px solid var(--weak);
  color: var(--weak);
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 11px;
  margin-left: 2px;
  cursor: help;
}
</style>
