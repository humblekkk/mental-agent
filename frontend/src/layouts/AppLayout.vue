<template>
  <div class="app-shell">
    <AppSidebar />
    <main class="page-main">
      <AppTopbar />
      <slot />
    </main>
  </div>
</template>

<script setup lang="ts">
import AppSidebar from '../components/common/AppSidebar.vue'
import AppTopbar from '../components/common/AppTopbar.vue'
</script>
