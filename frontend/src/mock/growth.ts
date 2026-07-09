import type { GrowthStat, PressureSource, TrendPoint } from '../types/pattern'

export const growthStats: GrowthStat[] = [
  { title: '本周情绪波动', value: '较平稳', caption: '波动幅度较上周 ↓12%', tone: 'purple' },
  { title: '高频话题', value: '5 个', caption: '较上周 +1 个', tone: 'blue' },
  { title: '积极变化', value: '7 次', caption: '较上周 +2 次', tone: 'green' },
  { title: '陪伴天数', value: '28 天', caption: '我们一起走过的日子', tone: 'orange' }
]

export const trendPoints: TrendPoint[] = [
  { date: '5/02', score: 3 },
  { date: '5/07', score: 4 },
  { date: '5/12', score: 3 },
  { date: '5/17', score: 2 },
  { date: '5/22', score: 4 },
  { date: '5/27', score: 2 },
  { date: '6/01', score: 3 }
]

export const topics = ['学业', '项目', '论文', '睡眠', '导师沟通', '时间管理', '未来规划', '人际关系', '压力', '拖延']

export const pressureSources: PressureSource[] = [
  { name: '学业与论文压力', level: '偏高', score: 86, tone: 'purple' },
  { name: '自我期待与完美主义', level: '中等', score: 68, tone: 'blue' },
  { name: '未来不确定性', level: '中等', score: 62, tone: 'green' },
  { name: '人际关系与沟通', level: '偏低', score: 42, tone: 'orange' }
]

export const patternSummaries = [
  '你经常在深夜提到学业压力，可能因为白天忙碌而积累。',
  '导师沟通话题容易触发紧张感，但事后你常会进行积极反思。',
  '周末情绪更容易波动，可能与休息节奏或计划安排有关。'
]

export const positiveChanges = [
  '你最近更愿意表达真实感受了，这是很大的进步。',
  '面对困难时，你越来越能主动寻求支持。',
  '你在时间管理上做了很多尝试，并开始找到适合自己的节奏。'
]
