import { describe, it, expect, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import InlineError from '../common/InlineError.vue'

describe('InlineError', () => {
  it('renders nothing when message is empty', () => {
    const wrapper = mount(InlineError, { props: { message: '' } })
    expect(wrapper.find('.inline-error').exists()).toBe(false)
  })

  it('renders error message', () => {
    const wrapper = mount(InlineError, {
      props: { message: '网络连接失败' },
    })
    expect(wrapper.find('.error-text').text()).toBe('网络连接失败')
    expect(wrapper.find('.error-retry').exists()).toBe(false)
  })

  it('renders retry button when callback provided', () => {
    const retryFn = vi.fn()
    const wrapper = mount(InlineError, {
      props: { message: '加载失败', retry: retryFn },
    })
    expect(wrapper.find('.error-retry').exists()).toBe(true)
  })

  it('calls retry on button click', async () => {
    const retryFn = vi.fn()
    const wrapper = mount(InlineError, {
      props: { message: '加载失败', retry: retryFn },
    })
    await wrapper.find('.error-retry').trigger('click')
    expect(retryFn).toHaveBeenCalledOnce()
  })
})
