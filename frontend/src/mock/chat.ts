import type { ChatStatePayload } from '../types/chat'
import { mockMemories } from './memory'

export const mockChat: ChatStatePayload = {
  emotion: '焦虑',
  riskLevel: 1,
  rhythmDelayMs: 1000,
  usedMemories: [mockMemories[0], mockMemories[2]],
  messages: [
    { id: 1, role: 'user', content: '最近论文压力很大', time: '14:32' },
    {
      id: 2,
      role: 'assistant',
      content: '听起来这段时间确实不容易。能说说最近让你有压力的是哪一部分吗？',
      time: '14:32'
    },
    {
      id: 3,
      role: 'user',
      content: '一方面是写作进度慢，另一方面又担心结果不够好',
      time: '14:33'
    },
    {
      id: 4,
      role: 'assistant',
      content: '你对自己要求很高，也在努力把事情做好。写作进度慢可能会让你更焦虑，对吗？',
      time: '14:33'
    },
    { id: 5, role: 'user', content: '对，总觉得别人都比我快，我有点跟不上了', time: '14:34' },
    { id: 6, role: 'assistant', content: '嗯...我在听。', time: '14:34', light: true }
  ]
}
