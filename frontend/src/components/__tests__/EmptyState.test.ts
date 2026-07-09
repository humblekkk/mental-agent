import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import EmptyState from '../common/EmptyState.vue'

describe('EmptyState', () => {
  it('renders default props', () => {
    const wrapper = mount(EmptyState)
    expect(wrapper.find('.empty-icon').text()).toBe('📭')
    expect(wrapper.find('.empty-title').text()).toBe('还没有内容')
    expect(wrapper.find('.empty-desc').exists()).toBe(false)
    expect(wrapper.find('.empty-action').exists()).toBe(false)
  })

  it('renders custom props', () => {
    const wrapper = mount(EmptyState, {
      props: {
        icon: '🧠',
        title: '没有记忆',
        description: '聊天后系统会自动记录',
        actionLabel: '开始聊天',
      },
    })
    expect(wrapper.find('.empty-icon').text()).toBe('🧠')
    expect(wrapper.find('.empty-title').text()).toBe('没有记忆')
    expect(wrapper.find('.empty-desc').text()).toBe('聊天后系统会自动记录')
    expect(wrapper.find('.empty-action').text()).toBe('开始聊天')
  })

  it('emits action when button clicked', async () => {
    const wrapper = mount(EmptyState, {
      props: { actionLabel: '重试' },
    })
    await wrapper.find('.empty-action').trigger('click')
    expect(wrapper.emitted('action')).toHaveLength(1)
  })
})
