import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import MemoryReferencePanel from '../chat/MemoryReferencePanel.vue'

describe('MemoryReferencePanel', () => {
  it('explains why a memory was referenced', () => {
    const wrapper = mount(MemoryReferencePanel, {
      props: {
        memories: [{
          id: 12,
          type: 'experience',
          content: '用户之前提到项目上线压力很大',
          note: '',
          confidence: 0.82,
          accessCount: 3,
          lastAccessedAt: '2026-07-19 22:00:00',
          retrieval_score: 0.86,
          retrieval_reason: '与本轮提到的“项目、压力”相关',
        }],
      },
      global: {
        stubs: { RouterLink: { template: '<a><slot /></a>' } },
      },
    })

    expect(wrapper.text()).toContain('与本轮提到的“项目、压力”相关')
    expect(wrapper.text()).toContain('相关度 86%')
  })
})
