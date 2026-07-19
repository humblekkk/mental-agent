import { defineStore } from 'pinia'
import { sendMessage, getChatHistory, type AgentDecisionSummary } from '../api/chat'
import { submitFeedback, type FeedbackReason } from '../api/feedback'
import { useUserStore } from './userStore'
import type { ChatMessage } from '../types/chat'
import type { MemoryItem } from '../types/memory'

export const useChatStore = defineStore('chat', {
  state: () => ({
    messages: [] as ChatMessage[],
    currentEmotion: 'neutral',
    riskLevel: 0,
    loading: false,
    error: null as string | null,
    usedMemories: [] as Pick<MemoryItem, 'id' | 'type' | 'content' | 'note'>[],
    ttsText: '',
    rhythmDelayMs: 1.2,
    ttsRate: '+0%' as string,
    ratedMessages: {} as Record<number, number>,
    currentDecision: null as AgentDecisionSummary | null
  }),
  actions: {
    async loadHistory() {
      const userStore = useUserStore()
      if (!userStore.currentUser?.id) return
      this.error = null
      try {
        const res = await getChatHistory(50)
        this.messages = res.data.items ?? []
      } catch (e: any) {
        this.error = e?.message || '加载对话历史失败'
      }
    },

    async submitFeedback(conversationId: number, rating: number, reason?: FeedbackReason) {
      this.error = null
      try {
        await submitFeedback({ conversation_id: conversationId, rating, reason })
        if (rating === 0) {
          delete this.ratedMessages[conversationId]
        } else {
          this.ratedMessages[conversationId] = rating
        }
      } catch (e: any) {
        // Feedback is non-critical — silent failure
        console.warn('Feedback submission failed:', e?.message)
      }
    },

    async sendMockMessage(content: string, voiceInput = false) {
      if (!content.trim()) return
      const localUserMessage: ChatMessage = { id: Date.now(), role: 'user', content, time: '现在' }
      this.messages.push(localUserMessage)
      this.loading = true
      this.error = null
      try {
        const response = await sendMessage({ message: content, voice_input: voiceInput })
        const [userMessage, assistantMessage] = response.data.messages
        this.messages = this.messages.filter((message) => message.id !== localUserMessage.id)
        if (userMessage) this.messages.push(userMessage)
        if (assistantMessage) this.messages.push(assistantMessage)
        this.currentEmotion = response.data.emotion
        this.riskLevel = response.data.risk_level
        this.rhythmDelayMs = response.data.rhythm_delay_ms ?? 1.2
        this.ttsRate = response.data.tts_rate ?? '+0%'
        this.usedMemories = response.data.used_memories
        this.currentDecision = response.data.agent_decision
      } catch (e: any) {
        this.error = e?.message || '发送失败，请稍后重试'
        this.currentDecision = null
      } finally {
        this.loading = false
      }
    }
  }
})
