import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import ChatMessage from '../chat/ChatMessage.vue'
import type { ChatMessage as ChatMessageType } from '../../types/chat'

// Mock voice store
vi.mock('../../stores/voiceStore', () => ({
  useVoiceStore: vi.fn(() => ({
    isPlaying: false,
    playingMessageId: null,
    ttsEnabled: true,
    playSpeech: vi.fn(),
    stopSpeech: vi.fn(),
  })),
}))

// Mock chat store (now used by ChatMessage for rhythm delay + TTS rate)
vi.mock('../../stores/chatStore', () => ({
  useChatStore: vi.fn(() => ({
    rhythmDelayMs: 1.2,
    ttsRate: '+0%',
  })),
}))

describe('ChatMessage', () => {
  it('renders user message on the right', () => {
    const msg: ChatMessageType = { id: 1, role: 'user', content: '今天心情不太好', time: '10:30' }
    const wrapper = mount(ChatMessage, { props: { message: msg } })
    expect(wrapper.find('.message-row').classes()).toContain('user')
    expect(wrapper.find('.bubble').text()).toContain('今天心情不太好')
    expect(wrapper.find('.time').text()).toBe('10:30')
  })

  it('renders assistant message on the left with avatar', () => {
    const msg: ChatMessageType = { id: 2, role: 'assistant', content: '我在这里听着', time: '10:31' }
    const wrapper = mount(ChatMessage, { props: { message: msg } })
    expect(wrapper.find('.message-row').classes()).toContain('assistant')
    expect(wrapper.find('.avatar').exists()).toBe(true)
    expect(wrapper.find('.bubble').text()).toContain('我在这里听着')
  })

  it('shows play button for assistant messages', () => {
    const msg: ChatMessageType = { id: 3, role: 'assistant', content: '你好', time: 'now' }
    const wrapper = mount(ChatMessage, { props: { message: msg } })
    expect(wrapper.find('.play-button').exists()).toBe(true)
  })

  it('does not show play button for user messages', () => {
    const msg: ChatMessageType = { id: 4, role: 'user', content: '你好', time: 'now' }
    const wrapper = mount(ChatMessage, { props: { message: msg } })
    expect(wrapper.find('.play-button').exists()).toBe(false)
  })

  it('asks for a reason before emitting thumbs-down feedback', async () => {
    const msg: ChatMessageType = { id: 5, role: 'assistant', content: '我在听', time: 'now' }
    const wrapper = mount(ChatMessage, { props: { message: msg } })
    const dislike = wrapper.find('button[aria-label="点踩"]')

    await dislike.trigger('click')
    expect(wrapper.find('.reason-menu').exists()).toBe(true)
    expect(wrapper.emitted('rate')).toBeUndefined()

    await wrapper.find('[role="menuitem"]').trigger('click')
    expect(wrapper.emitted('rate')?.[0]).toEqual([5, -1, 'missed_point'])
  })
})
