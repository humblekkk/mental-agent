import { defineStore } from 'pinia'
import { sendMessage, getChatHistory } from '../api/chat'
import { submitFeedback } from '../api/feedback'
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
    ratedMessages: {} as Record<number, number>
  }),
  actions: {
    async loadHistory() {
      const userStore = useUserStore()
      const userId = userStore.currentUser?.id
      if (!userId) return
      this.error = null
      try {
        const res = await getChatHistory(userId, 50)
        this.messages = res.data.items ?? []
      } catch (e: any) {
        this.error = e?.message || '加载对话历史失败'
      }
    },

    async submitFeedback(conversationId: number, rating: number) {
      const userStore = useUserStore()
      const userId = userStore.currentUser?.id ?? 1
      this.error = null
      try {
        await submitFeedback({ user_id: userId, conversation_id: conversationId, rating })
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
        const userStore = useUserStore()
        const userId = userStore.currentUser?.id ?? 1
        const response = await sendMessage({ user_id: userId, message: content, voice_input: voiceInput })
        const [userMessage, assistantMessage] = response.data.messages
        this.messages = this.messages.filter((message) => message.id !== localUserMessage.id)
        if (userMessage) this.messages.push(userMessage)
        if (assistantMessage) this.messages.push(assistantMessage)
        this.currentEmotion = response.data.emotion
        this.riskLevel = response.data.risk_level
        this.rhythmDelayMs = response.data.rhythm_delay_ms ?? 1.2
        this.ttsRate = response.data.tts_rate ?? '+0%'
        this.usedMemories = response.data.used_memories
      } catch (e: any) {
        this.error = e?.message || '发送失败，请稍后重试'
        this.messages.push({
          id: Date.now() + 1,
          role: 'assistant',
          content: '我听到了。你愿意从最让你放不下的那一小部分开始说吗？',
          time: '现在'
        })
      } finally {
        this.loading = false
      }
    }
  }
})
