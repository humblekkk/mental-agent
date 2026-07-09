<template>
  <span class="badge" :class="`badge-${tone}`">
    <slot />
  </span>
</template>

<script setup lang="ts">
defineProps<{ tone: 'purple' | 'green' | 'blue' | 'orange' }>()
</script>
