import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { ref } from 'vue'
import ChatInput from '../chat/ChatInput.vue'

const mockClearAsr = vi.fn()

// Mock voice store
vi.mock('../../stores/voiceStore', () => ({
  useVoiceStore: vi.fn(() => ({
    asrEnabled: true,
    clearAsr: mockClearAsr,
  })),
}))

// Mock composable with real Vue refs
const mockIsListening = ref(false)
const mockTranscript = ref('')
const mockAsrError = ref(null as string | null)

vi.mock('../../composables/useSpeechRecognition', () => ({
  useSpeechRecognition: vi.fn(() => ({
    isListening: mockIsListening,
    transcript: mockTranscript,
    error: mockAsrError,
    isSupported: ref(true),
    start: vi.fn(),
    stop: vi.fn(),
  })),
}))

describe('ChatInput', () => {
  it('renders textarea and send button', () => {
    const wrapper = mount(ChatInput, { props: { delay: 1.2 } })
    expect(wrapper.find('textarea').exists()).toBe(true)
    expect(wrapper.find('.send-button').exists()).toBe(true)
  })

  it('emits send with trimmed content', async () => {
    const wrapper = mount(ChatInput, { props: { delay: 1.2 } })
    const textarea = wrapper.find('textarea')
    await textarea.setValue('  你好世界  ')
    await wrapper.find('form').trigger('submit.prevent')
    expect(wrapper.emitted('send')).toBeTruthy()
    expect(wrapper.emitted('send')![0]).toEqual(['你好世界', false])
  })

  it('does not emit send for empty content', async () => {
    const wrapper = mount(ChatInput, { props: { delay: 1.2 } })
    await wrapper.find('form').trigger('submit.prevent')
    expect(wrapper.emitted('send')).toBeFalsy()
  })

  it('shows default placeholder when not listening', () => {
    mockIsListening.value = false
    const wrapper = mount(ChatInput, { props: { delay: 1.2 } })
    expect(wrapper.find('textarea').attributes('placeholder')).toBe('想说点什么...')
  })

  it('shows listening placeholder when recording', () => {
    mockIsListening.value = true
    const wrapper = mount(ChatInput, { props: { delay: 1.2 } })
    expect(wrapper.find('textarea').attributes('placeholder')).toBe('正在聆听...')
  })
})
