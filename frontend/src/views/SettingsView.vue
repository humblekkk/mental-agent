<template>
  <AppLayout>
    <section class="settings-page">
      <div class="settings-grid">
        <BaseCard>
          <h2>用户信息</h2>
          <p>昵称：{{ userStore.currentUser?.nickname ?? '—' }}</p>
          <p>账号：{{ userStore.currentUser?.username ?? '—' }}</p>
          <button class="logout-btn" @click="userStore.logout()">退出登录</button>
        </BaseCard>
        <BaseCard>
          <h2>语音开关</h2>
          <label><input type="checkbox" v-model="voiceStore.asrEnabled" /> 启用语音输入</label>
          <label><input type="checkbox" v-model="voiceStore.ttsEnabled" /> 启用语音播放</label>
        </BaseCard>
        <BaseCard>
          <h2>记忆使用</h2>
          <label><input type="checkbox" v-model="memoryEnabled" /> 在对话中参考长期记忆</label>
          <p>你可以随时在记忆管理中查看、编辑或删除。</p>
        </BaseCard>
        <BaseCard>
          <h2>边界说明</h2>
          <p>小陪用于日常情绪支持，不替代专业医疗服务。如有需要，可以联系专业支持资源。</p>
        </BaseCard>
      </div>
    </section>
  </AppLayout>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import AppLayout from '../layouts/AppLayout.vue'
import BaseCard from '../components/common/BaseCard.vue'
import { useUserStore } from '../stores/userStore'
import { useVoiceStore } from '../stores/voiceStore'

const userStore = useUserStore()
const voiceStore = useVoiceStore()
const memoryEnabled = ref(true)
</script>

<style scoped>
.settings-grid {
  margin-top: 28px;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
  max-width: 900px;
}

.settings-page {
  height: 100%;
  max-width: 960px;
  overflow-y: auto;
  overflow-x: hidden;
  padding-right: 4px;
  scrollbar-width: thin;
  scrollbar-color: rgba(139, 124, 246, 0.18) transparent;
}

.settings-page::-webkit-scrollbar {
  width: 6px;
}

.settings-page::-webkit-scrollbar-track {
  background: transparent;
}

.settings-page::-webkit-scrollbar-thumb {
  background: rgba(139, 124, 246, 0.18);
  border-radius: 999px;
}

.settings-grid :deep(.base-card) {
  min-height: 158px;
}

h2 {
  margin: 0 0 14px;
  font-size: 20px;
}

p,
label {
  color: var(--muted);
  line-height: 1.65;
  font-size: 15px;
}

label {
  display: block;
  margin: 10px 0;
}

input {
  accent-color: var(--primary);
}

.logout-btn {
  margin-top: 16px;
  padding: 8px 20px;
  border: 1px solid #e88b8b;
  border-radius: 8px;
  background: transparent;
  color: #c45a5a;
  font-size: 14px;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
}

.logout-btn:hover {
  background: #c45a5a;
  color: #fff;
}

@media (max-width: 760px) {
  .settings-grid {
    grid-template-columns: 1fr;
  }
}
</style>
