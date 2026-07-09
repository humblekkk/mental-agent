import type { MemoryItem } from '../types/memory'

export const memoryTypeLabels = {
  all: '全部',
  profile: '用户画像',
  preference: '用户偏好',
  experience: '重要经历',
  issue: '长期困扰',
  pattern: '情绪模式'
}

export const mockMemories: MemoryItem[] = [
  {
    id: 1,
    type: 'profile',
    label: '用户画像',
    content: '软件工程专业学生',
    note: '正在读本科，主修软件工程，喜欢编程和算法。',
    importance: 5,
    updatedAt: '2024-05-20 14:32',
    color: 'purple'
  },
  {
    id: 2,
    type: 'preference',
    label: '用户偏好',
    content: '喜欢讨论技术问题',
    note: '尤其关注 AI 工程和前端开发。',
    importance: 4,
    updatedAt: '2024-05-20 14:30',
    color: 'green'
  },
  {
    id: 3,
    type: 'issue',
    label: '长期困扰',
    content: '长期面临项目压力',
    note: '课程与项目经常叠加，容易在晚上感到紧绷。',
    importance: 5,
    updatedAt: '2024-05-19 21:18',
    color: 'orange'
  },
  {
    id: 4,
    type: 'experience',
    label: '重要经历',
    content: '曾参加 AI 竞赛，当时情绪焦虑',
    note: '比赛期间对结果期待较高，也积累了很多实践经验。',
    importance: 3,
    updatedAt: '2024-05-18 16:45',
    color: 'blue'
  },
  {
    id: 5,
    type: 'pattern',
    label: '情绪模式',
    content: '经常在深夜讨论学业压力',
    note: '白天忙碌后，夜间更容易集中表达压力。',
    importance: 4,
    updatedAt: '2024-05-18 00:42',
    color: 'purple'
  }
]
