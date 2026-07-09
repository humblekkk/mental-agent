export interface GrowthStat {
  title: string
  value: string
  caption: string
  tone: 'purple' | 'blue' | 'green' | 'orange'
}

export interface TrendPoint {
  date: string
  score: number
}

export interface PressureSource {
  name: string
  level: string
  score: number
  tone: 'purple' | 'blue' | 'green' | 'orange'
}
