<template>
  <AppLayout>
    <section class="chat-page">
      <div class="status-card soft-card">
        <EmotionBadge :emotion="chat.currentEmotion" />
        <RiskBadge :level="chat.riskLevel" />
      </div>
      <CrisisCard v-if="chat.riskLevel >= 3" />
      <AgentDecisionPanel :decision="chat.currentDecision" />
      <div class="chat-grid">
        <section class="conversation">
          <div ref="messageListRef" class="message-list">
            <InlineError v-if="chat.error" :message="chat.error" :retry="() => chat.loadHistory()" />
            <EmptyState
              v-if="!chat.loading && !chat.error && chat.messages.length === 0"
              icon="💬"
              title="开始对话吧"
              description="和小陪说说你此刻的心情，我会认真倾听"
            />
            <ChatMessage
              v-for="message in chat.messages"
              :key="message.id"
              :message="message"
              :rated="chat.ratedMessages[message.id] ?? 0"
              @rate="(msgId, rating, reason) => chat.submitFeedback(msgId, rating, reason)"
            />
            <LoadingState v-if="chat.loading" />
          </div>
          <ChatInput v-if="chat.riskLevel < 3" :delay="chat.rhythmDelayMs" @send="chat.sendMockMessage" />
        </section>
        <aside class="right-rail">
          <MemoryReferencePanel :memories="chat.usedMemories" />
          <div class="encourage soft-card">🪴 <span>慢慢来，我们一步一步理清。<br />你已经在努力了 💜</span></div>
        </aside>
      </div>
    </section>
  </AppLayout>
</template>

<script setup lang="ts">
import { nextTick, onMounted, ref, watch } from 'vue'
import AppLayout from '../layouts/AppLayout.vue'
import ChatInput from '../components/chat/ChatInput.vue'
import ChatMessage from '../components/chat/ChatMessage.vue'
import EmotionBadge from '../components/chat/EmotionBadge.vue'
import MemoryReferencePanel from '../components/chat/MemoryReferencePanel.vue'
import RiskBadge from '../components/chat/RiskBadge.vue'
import CrisisCard from '../components/chat/CrisisCard.vue'
import AgentDecisionPanel from '../components/chat/AgentDecisionPanel.vue'
import EmptyState from '../components/common/EmptyState.vue'
import InlineError from '../components/common/InlineError.vue'
import LoadingState from '../components/common/LoadingState.vue'
import { useChatStore } from '../stores/chatStore'

const chat = useChatStore()
const messageListRef = ref<HTMLElement | null>(null)

function scrollMessagesToBottom() {
  nextTick(() => {
    const el = messageListRef.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

onMounted(() => {
  chat.loadHistory()
  scrollMessagesToBottom()
})
watch(() => chat.messages.length, scrollMessagesToBottom)
</script>

<style scoped>
.chat-page {
  height: 100%;
  max-width: 1200px;
  padding-right: 0;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.status-card {
  width: 100%;
  display: grid;
  grid-template-columns: 1fr 1fr;
  margin: 24px 0 16px;
}

.status-card > :first-child {
  border-right: 1px solid var(--border);
}

.chat-grid {
  flex: 1;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 28px;
  min-height: 0;
  padding-bottom: 16px;
}

.conversation {
  min-width: 0;
  min-height: 0;
  display: grid;
  grid-template-rows: minmax(0, 1fr) auto;
}

.message-list {
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 2px 8px 20px 0;
  scrollbar-width: thin;
  scrollbar-color: rgba(139, 124, 246, 0.22) transparent;
}

.message-list::-webkit-scrollbar,
.right-rail::-webkit-scrollbar {
  width: 6px;
}

.message-list::-webkit-scrollbar-track,
.right-rail::-webkit-scrollbar-track {
  background: transparent;
}

.message-list::-webkit-scrollbar-thumb,
.right-rail::-webkit-scrollbar-thumb {
  background: rgba(139, 124, 246, 0.18);
  border-radius: 999px;
}

.right-rail {
  display: grid;
  align-content: start;
  gap: 18px;
  width: 280px;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  padding-right: 2px;
  scrollbar-width: thin;
  scrollbar-color: rgba(139, 124, 246, 0.18) transparent;
}

.encourage {
  display: flex;
  gap: 12px;
  padding: 16px 18px;
  color: var(--muted);
  line-height: 1.65;
  font-size: 14px;
}

@media (max-width: 1200px) {
  .chat-grid {
    grid-template-columns: 1fr;
  }

  .right-rail {
    display: none;
  }
}

@media (max-width: 720px) {
  .status-card { margin: 8px 0 10px; }
  .chat-grid { padding-bottom: 4px; }
  .message-list { padding-right: 2px; padding-bottom: 12px; }
}
</style>
