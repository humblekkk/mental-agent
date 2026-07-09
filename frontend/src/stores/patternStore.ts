import { defineStore } from 'pinia'
import { getGrowthSummary, getEmotionTrend } from '../api/growth'
import { getPatterns, refreshPatterns } from '../api/pattern'
import type { GrowthStat, TrendPoint, PressureSource } from '../types/pattern'

export const usePatternStore = defineStore('pattern', {
  state: () => ({
    stats: [] as GrowthStat[],
    trend: [] as TrendPoint[],
    topics: [] as string[],
    pressureSources: [] as PressureSource[],
    patternSummaries: [] as string[],
    positiveChanges: [] as string[],
    selectedDays: 30,
    loading: false,
    error: null as string | null,
  }),

  actions: {
    async loadPatterns() {
      this.loading = true
      this.error = null
      try {
        const [summaryRes, patternRes] = await Promise.all([
          getGrowthSummary(),
          getPatterns()
        ])

        const summaryData = summaryRes.data
        if (summaryData) {
          this.stats = (summaryData.stats as GrowthStat[]) ?? []
          this.trend = (summaryData.trend as TrendPoint[]) ?? []
          this.topics = (summaryData.topics as string[]) ?? []
          this.pressureSources = (summaryData.pressure_sources as PressureSource[]) ?? []
          this.positiveChanges = (summaryData.positive_changes as string[]) ?? []
        }

        const patternData = patternRes.data
        if (patternData) {
          this.patternSummaries = (patternData.summaries as string[]) ?? []
          if (patternData.positive_changes?.length) {
            this.positiveChanges = [...new Set([...this.positiveChanges, ...(patternData.positive_changes as string[])])]
          }
        }
      } catch (e: any) {
        this.error = e?.message || '加载成长数据失败'
      } finally {
        this.loading = false
      }
    },

    async refreshPatterns() {
      this.loading = true
      this.error = null
      try {
        const res = await refreshPatterns()
        const data = res.data
        if (data) {
          this.patternSummaries = (data.summaries as string[]) ?? []
          if (data.positive_changes?.length) {
            this.positiveChanges = [...new Set([...this.positiveChanges, ...(data.positive_changes as string[])])]
          }
        }
        // Reload growth summary to get updated stats
        const summaryRes = await getGrowthSummary()
        const summaryData = summaryRes.data
        if (summaryData) {
          this.stats = (summaryData.stats as GrowthStat[]) ?? []
          this.trend = (summaryData.trend as TrendPoint[]) ?? []
          this.topics = (summaryData.topics as string[]) ?? []
          this.pressureSources = (summaryData.pressure_sources as PressureSource[]) ?? []
          this.positiveChanges = [...new Set([...this.positiveChanges, ...((summaryData.positive_changes as string[]) ?? [])])]
        }
      } catch (e: any) {
        this.error = e?.message || '刷新数据失败'
      } finally {
        this.loading = false
      }
    }
  }
})
