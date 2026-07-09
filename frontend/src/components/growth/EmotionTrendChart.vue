<template>
  <BaseCard class="trend-card">
    <div class="card-title">
      <h2>情绪趋势 <span>i</span></h2>
      <div class="range-tabs">
        <button>7 天</button>
        <button class="active">30 天</button>
        <button>90 天</button>
      </div>
    </div>
    <div ref="chartEl" class="chart"></div>
  </BaseCard>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import * as echarts from 'echarts'
import BaseCard from '../common/BaseCard.vue'
import type { TrendPoint } from '../../types/pattern'

const props = defineProps<{ points: TrendPoint[] }>()
const chartEl = ref<HTMLElement | null>(null)

onMounted(() => {
  if (!chartEl.value) return
  const chart = echarts.init(chartEl.value)
  chart.setOption({
    grid: { left: 54, right: 20, top: 18, bottom: 32 },
    xAxis: {
      type: 'category',
      data: props.points.map((point) => point.date),
      axisLine: { lineStyle: { color: '#e5e1dc' } },
      axisTick: { show: false }
    },
    yAxis: {
      type: 'value',
      min: 1,
      max: 5,
      interval: 1,
      axisLabel: {
        formatter: (value: number) => ({ 1: '疲惫', 2: '低落', 3: '一般', 4: '平静', 5: '很好' })[value] ?? ''
      },
      splitLine: { lineStyle: { type: 'dashed', color: '#e9e5ef' } }
    },
    series: [
      {
        type: 'line',
        smooth: true,
        data: props.points.map((point) => point.score),
        symbolSize: 11,
        lineStyle: { color: '#8B7CF6', width: 3 },
        itemStyle: { color: '#8B7CF6', borderWidth: 3, borderColor: '#fff' },
        areaStyle: { color: 'rgba(139, 124, 246, 0.08)' }
      }
    ]
  })
  window.addEventListener('resize', () => chart.resize())
})
</script>

<style scoped>
.trend-card {
  height: 320px;
}

.card-title {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: center;
}

h2 {
  margin: 0;
  font-size: 20px;
}

h2 span {
  color: var(--weak);
  font-size: 15px;
}

.range-tabs {
  border: 1px solid var(--border);
  border-radius: 12px;
  overflow: hidden;
}

.range-tabs button {
  border: 0;
  padding: 7px 13px;
  background: #fff;
  color: var(--muted);
}

.range-tabs .active {
  color: #6755dc;
  background: rgba(139, 124, 246, 0.12);
}

.chart {
  height: 246px;
}
</style>
