<template>
  <div class="not-found-page">
    <div class="not-found-card">
      <div class="error-code">404</div>
      <h2>页面未找到</h2>
      <p>你访问的页面不存在，可能已被移除或地址有误。</p>
      <router-link to="/chat" class="back-link">返回聊天</router-link>
    </div>
  </div>
</template>

<script setup lang="ts">
</script>

<style scoped>
.not-found-page {
  height: 100vh;
  display: grid;
  place-items: center;
  background: var(--bg, #FAF9F7);
}

.not-found-card {
  text-align: center;
  padding: 48px;
  background: var(--surface, #fff);
  border-radius: 20px;
  box-shadow: var(--shadow-md, 0 6px 20px rgba(0,0,0,0.07));
}

.error-code {
  font-size: 72px;
  font-weight: 800;
  color: var(--primary, #8b7cf6);
  line-height: 1;
  margin-bottom: 12px;
}

h2 {
  font-size: 24px;
  color: var(--text-heading, #1a1f2e);
  margin: 0 0 8px;
}

p {
  color: var(--muted, #888);
  margin: 0 0 24px;
}

.back-link {
  display: inline-block;
  padding: 10px 28px;
  background: var(--primary, #8b7cf6);
  color: #fff;
  border-radius: 10px;
  text-decoration: none;
  font-weight: 600;
  transition: opacity 0.15s;
}

.back-link:hover {
  opacity: 0.85;
}
</style>
