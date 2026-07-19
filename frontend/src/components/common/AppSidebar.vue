<template>
  <aside class="sidebar">
    <RouterLink class="brand" to="/chat">
      <div class="brand-mark">小</div>
      <div class="brand-copy">
        <strong>小陪</strong>
        <span>Emotion Companion AI</span>
      </div>
    </RouterLink>

    <nav class="nav-list">
      <RouterLink v-for="item in navItems" :key="item.to" class="nav-item" :to="item.to">
        <span class="nav-symbol">
          <component :is="item.icon" />
        </span>
        <span>{{ item.label }}</span>
      </RouterLink>
    </nav>

    <div class="side-note">
      <div class="note-art">
        <span></span>
      </div>
      <p>我会记得你说的话<br />也会陪你慢慢前行</p>
      <span class="heart">♥</span>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { ChatDotRound, DataLine, Notebook, Setting } from '@element-plus/icons-vue'

const navItems = [
  { to: '/chat', label: '聊天', icon: ChatDotRound },
  { to: '/memory', label: '记忆', icon: Notebook },
  { to: '/growth', label: '成长', icon: DataLine },
  { to: '/settings', label: '设置', icon: Setting }
]
</script>

<style scoped>
.sidebar {
  width: 260px;
  height: 100vh;
  min-height: 0;
  padding: 32px 14px 24px;
  border-right: 1px solid rgba(139, 124, 246, 0.1);
  background: linear-gradient(180deg, rgba(255, 252, 248, 0.96), rgba(255, 255, 255, 0.9));
  display: flex;
  flex-direction: column;
  box-shadow: 2px 0 24px rgba(139, 124, 246, 0.05);
}

.brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 12px;
  color: inherit;
  text-decoration: none;
}

.brand-mark {
  width: 52px;
  height: 52px;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 23px;
  font-weight: 800;
  border-radius: 18px;
  background: radial-gradient(circle at 35% 25%, #f3d6c5, #8b7cf6 70%);
  box-shadow: 0 12px 28px rgba(139, 124, 246, 0.24);
  flex-shrink: 0;
}

.brand-copy strong {
  display: block;
  font-size: 28px;
  line-height: 1;
  font-weight: 800;
  color: var(--text-heading);
}

.brand-copy span {
  display: block;
  margin-top: 4px;
  color: var(--muted);
  font-size: 11px;
  letter-spacing: 0.3px;
  white-space: nowrap;
}

.nav-list {
  margin-top: 44px;
  display: grid;
  gap: 6px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 14px;
  min-height: 52px;
  padding: 0 18px;
  border-radius: 16px;
  color: var(--text);
  text-decoration: none;
  font-size: 17px;
  font-weight: 650;
  transition: background 0.15s, color 0.15s;
}

.nav-item:hover {
  background: rgba(139, 124, 246, 0.06);
}

.nav-symbol {
  width: 24px;
  height: 24px;
  flex: 0 0 24px;
  display: grid;
  place-items: center;
}

.nav-symbol :deep(svg) {
  width: 22px;
  height: 22px;
  display: block;
}

.nav-item.router-link-active {
  color: var(--primary-strong);
  background: linear-gradient(90deg, rgba(139, 124, 246, 0.14), rgba(139, 124, 246, 0.04));
  box-shadow: inset 3px 0 0 var(--primary);
}

.side-note {
  margin: auto 8px 0;
  padding: 0 14px 16px;
  border: 1px solid rgba(139, 124, 246, 0.1);
  border-radius: 18px;
  background: rgba(255, 253, 249, 0.9);
  color: #5a6fa8;
  line-height: 1.6;
  font-size: 13px;
  box-shadow: var(--shadow-sm);
}

.note-art {
  height: 80px;
  margin: 0 -14px 12px;
  border-radius: 16px 16px 0 0;
  background: linear-gradient(160deg, #f5dbb8, #cce8f0 72%);
  position: relative;
  overflow: hidden;
}

.note-art span {
  position: absolute;
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.7);
  right: 38px;
  top: 26px;
}

.side-note p {
  margin: 0 0 10px;
}

.heart {
  color: #8b7cf6;
}

@media (max-width: 1024px) {
  .sidebar {
    width: 92px;
    padding: 24px 10px 18px;
  }

  .brand-copy,
  .nav-item > span:last-child,
  .side-note {
    display: none;
  }

  .brand,
  .nav-item {
    justify-content: center;
    padding: 0;
  }
}

@media (max-width: 720px) {
  .sidebar {
    position: fixed;
    z-index: 20;
    inset: auto 0 0;
    width: 100%;
    height: 66px;
    padding: 6px 10px;
    border-right: 0;
    border-top: 1px solid var(--border);
    background: rgba(255, 255, 255, 0.96);
    box-shadow: 0 -6px 20px rgba(43, 55, 78, 0.08);
  }

  .brand { display: none; }
  .nav-list { width: 100%; margin: 0; grid-template-columns: repeat(4, 1fr); gap: 4px; }
  .nav-item { min-height: 52px; flex-direction: column; gap: 2px; border-radius: 8px; font-size: 11px; }
  .nav-item > span:last-child { display: inline; }
  .nav-symbol { width: 22px; height: 22px; flex-basis: 22px; }
  .nav-symbol :deep(svg) { width: 20px; height: 20px; }
  .nav-item.router-link-active { box-shadow: inset 0 -2px 0 var(--primary); }
}
</style>
