<template>
  <AppLayout>
    <section class="settings-page">
      <div class="settings-grid">
        <BaseCard>
          <h2>用户信息</h2>
          <div class="profile-row">
            <label>昵称</label>
            <div class="nickname-edit">
              <input
                v-model="nicknameDraft"
                class="nickname-input"
                :disabled="savingNickname"
                @keyup.enter="saveNickname"
              />
              <button
                class="save-nickname-btn"
                :disabled="savingNickname || nicknameDraft === userStore.currentUser?.nickname"
                @click="saveNickname"
              >
                {{ savingNickname ? '保存中…' : '保存' }}
              </button>
            </div>
          </div>
          <p>账号：{{ userStore.currentUser?.username ?? '—' }}</p>
          <button class="logout-btn" @click="userStore.logout()">退出登录</button>
        </BaseCard>
        <BaseCard>
          <h2>语音开关</h2>
          <label class="switch-row">
            <span>浏览器语音转写</span>
            <input type="checkbox" v-model="voiceStore.asrEnabled" />
          </label>
          <label class="switch-row">
            <span>回复语音播放</span>
            <input type="checkbox" v-model="voiceStore.ttsEnabled" />
          </label>
        </BaseCard>
        <BaseCard>
          <h2>记忆与隐私</h2>
          <p>长期记忆始终由你管理。</p>
          <RouterLink class="memory-link" to="/memory">查看记忆</RouterLink>
        </BaseCard>
        <BaseCard class="agent-preference-card">
          <div class="preference-heading">
            <h2>Agent 学习偏好</h2>
            <button
              class="reset-preferences-btn"
              :disabled="resettingPreferences"
              @click="resetPreferences"
            >{{ resetConfirm ? '确认重置' : '重置' }}</button>
          </div>
          <p v-if="!agentPreferences" class="preference-empty">尚未形成明确偏好。</p>
          <dl v-else class="preference-list">
            <div><dt>回复长度</dt><dd>{{ preferenceLabel(agentPreferences.preferred_length) }}</dd></div>
            <div><dt>建议方式</dt><dd>{{ preferenceLabel(agentPreferences.advice_tendency) }}</dd></div>
            <div><dt>提问频率</dt><dd>{{ preferenceLabel(agentPreferences.question_frequency) }}</dd></div>
            <div><dt>记忆引用</dt><dd>{{ preferenceLabel(agentPreferences.memory_reference) }}</dd></div>
          </dl>
          <p v-if="agentPreferences" class="feedback-count">
            已参考 {{ agentPreferences.positive_feedback_count + agentPreferences.negative_feedback_count }} 条反馈
          </p>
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
import { onMounted, ref, watch } from 'vue'
import AppLayout from '../layouts/AppLayout.vue'
import BaseCard from '../components/common/BaseCard.vue'
import { useUserStore } from '../stores/userStore'
import { useVoiceStore } from '../stores/voiceStore'
import {
  getAgentPreferences,
  resetAgentPreferences,
  type AgentPreferences,
} from '../api/feedback'

const userStore = useUserStore()
const voiceStore = useVoiceStore()
const agentPreferences = ref<AgentPreferences | null>(null)
const resettingPreferences = ref(false)
const resetConfirm = ref(false)
const nicknameDraft = ref(userStore.currentUser?.nickname ?? '')
const savingNickname = ref(false)

watch(() => userStore.currentUser?.nickname, (val) => {
  if (val) nicknameDraft.value = val
})

async function saveNickname() {
  if (!nicknameDraft.value.trim() || savingNickname.value) return
  savingNickname.value = true
  try {
    await userStore.updateNickname(nicknameDraft.value.trim())
  } finally {
    savingNickname.value = false
  }
}

const preferenceLabels: Record<string, string> = {
  balanced: '均衡',
  short: '简短',
  long: '详细',
  ask_first: '先询问再建议',
  low: '较少',
  subtle: '自然带入',
  none: '不引用',
  high: '避免模板化',
}

function preferenceLabel(value: string) {
  return preferenceLabels[value] ?? value
}

async function resetPreferences() {
  if (resettingPreferences.value) return
  if (!resetConfirm.value) {
    resetConfirm.value = true
    window.setTimeout(() => { resetConfirm.value = false }, 4000)
    return
  }
  resettingPreferences.value = true
  try {
    const data = await resetAgentPreferences()
    agentPreferences.value = data.data
  } finally {
    resettingPreferences.value = false
    resetConfirm.value = false
  }
}

onMounted(async () => {
  try {
    const preferences = await getAgentPreferences()
    agentPreferences.value = preferences.data
  } catch {
    agentPreferences.value = null
  }
})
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

.switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin: 12px 0;
}

.switch-row input {
  width: 38px;
  height: 20px;
  cursor: pointer;
}

.memory-link {
  display: inline-flex;
  margin-top: 8px;
  color: var(--primary);
  font-size: 14px;
  font-weight: 650;
  text-decoration: none;
}

.agent-preference-card {
  grid-column: span 2;
}

.profile-row {
  margin: 8px 0;
}

.profile-row label {
  display: block;
  margin: 0 0 4px;
  font-size: 13px;
  color: var(--muted);
}

.nickname-edit {
  display: flex;
  gap: 8px;
  align-items: center;
}

.nickname-input {
  flex: 1;
  padding: 6px 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  font-size: 15px;
  background: var(--surface);
  color: var(--text);
  outline: none;
  transition: border-color 0.15s;
}

.nickname-input:focus {
  border-color: var(--primary);
}

.save-nickname-btn {
  padding: 6px 14px;
  border: 1px solid var(--primary);
  border-radius: 8px;
  background: transparent;
  color: var(--primary);
  font-size: 13px;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.15s, color 0.15s;
}

.save-nickname-btn:hover:not(:disabled) {
  background: var(--primary);
  color: #fff;
}

.save-nickname-btn:disabled {
  opacity: 0.4;
  cursor: default;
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

.preference-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.preference-heading h2 {
  margin-bottom: 0;
}

.reset-preferences-btn {
  border: 0;
  background: transparent;
  color: var(--primary);
  font-size: 13px;
  cursor: pointer;
}

.reset-preferences-btn:disabled {
  opacity: 0.45;
}

.preference-list {
  margin: 14px 0 0;
}

.preference-list div {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 5px 0;
  font-size: 14px;
}

.preference-list dt {
  color: var(--muted);
}

.preference-list dd {
  margin: 0;
  color: var(--text);
}

.preference-empty,
.feedback-count {
  margin-bottom: 0;
  color: var(--muted);
  font-size: 13px;
}

@media (max-width: 760px) {
  .settings-grid {
    grid-template-columns: 1fr;
    margin-top: 12px;
    gap: 12px;
  }

  .agent-preference-card { grid-column: auto; }
  .settings-grid :deep(.base-card) { min-height: 0; }
}
</style>
