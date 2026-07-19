import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import AgentDecisionPanel from '../chat/AgentDecisionPanel.vue'
import type { AgentDecisionSummary } from '../../api/chat'

const decision: AgentDecisionSummary = {
  emotion: 'stress',
  emotion_intensity: 0.7,
  risk_level: 1,
  intent: 'venting',
  conversation_stage: 'listening',
  response_strategy: 'listen',
  response_variant: 0,
  selected_memory_ids: [12],
  memory_usage_mode: 'subtle',
  voice_delay_ms: 1800,
  tts_rate: '+0%',
  safety_action: null,
  confidence: 0.8,
}

describe('AgentDecisionPanel', () => {
  it('renders a user-facing strategy summary and expandable details', async () => {
    const wrapper = mount(AgentDecisionPanel, { props: { decision } })
    expect(wrapper.text()).toContain('这一轮先倾听')
    expect(wrapper.text()).toContain('参考了相关记忆')
    expect(wrapper.find('.decision-details').exists()).toBe(false)

    await wrapper.find('.decision-summary').trigger('click')

    expect(wrapper.find('.decision-details').exists()).toBe(true)
    expect(wrapper.text()).toContain('舒缓回应')
    expect(wrapper.text()).not.toContain('0.8')
  })

  it('does not render before the first Agent decision', () => {
    const wrapper = mount(AgentDecisionPanel, { props: { decision: null } })
    expect(wrapper.find('.decision-panel').exists()).toBe(false)
  })
})
