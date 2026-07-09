<template>
  <AppLayout>
    <section class="growth-page">
      <LoadingState v-if="pattern.loading" />
      <InlineError
        v-if="!pattern.loading && pattern.error"
        :message="pattern.error"
        :retry="() => pattern.loadPatterns()"
      />
      <EmptyState
        v-if="!pattern.loading && !pattern.error && pattern.stats.length === 0"
        icon="🌱"
        title="还没有成长数据"
        description="多和小陪聊聊天，系统会自动分析你的情绪变化和成长轨迹"
        action-label="刷新数据"
        @action="pattern.refreshPatterns()"
      />
      <template v-if="!pattern.loading && !pattern.error && pattern.stats.length > 0">
        <div class="stats-grid">
          <GrowthStatCard v-for="stat in pattern.stats" :key="stat.title" :stat="stat" />
        </div>
        <div class="growth-grid">
          <EmotionTrendChart :points="pattern.trend" />
          <TopicCloud :topics="pattern.topics" />
          <div class="insights-grid">
            <PressureSourceList :sources="pattern.pressureSources" />
            <PatternSummary :items="pattern.patternSummaries" />
            <PositiveChangeCard :items="pattern.positiveChanges" />
          </div>
        </div>
        <p class="growth-footer">成长不是一条直线，你已经在悄悄变得更好了 💜</p>
      </template>
    </section>
  </AppLayout>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import AppLayout from '../layouts/AppLayout.vue'
import EmotionTrendChart from '../components/growth/EmotionTrendChart.vue'
import GrowthStatCard from '../components/growth/GrowthStatCard.vue'
import PatternSummary from '../components/growth/PatternSummary.vue'
import PositiveChangeCard from '../components/growth/PositiveChangeCard.vue'
import PressureSourceList from '../components/growth/PressureSourceList.vue'
import TopicCloud from '../components/growth/TopicCloud.vue'
import EmptyState from '../components/common/EmptyState.vue'
import InlineError from '../components/common/InlineError.vue'
import LoadingState from '../components/common/LoadingState.vue'
import { usePatternStore } from '../stores/patternStore'

const pattern = usePatternStore()

onMounted(() => {
  pattern.loadPatterns()
})
</script>

<style scoped>
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 24px;
  margin: 28px 0 22px;
}

.growth-page {
  height: 100%;
  max-width: 1200px;
  overflow-y: auto;
  overflow-x: hidden;
  padding-right: 4px;
  scrollbar-width: thin;
  scrollbar-color: rgba(139, 124, 246, 0.18) transparent;
}

.growth-page::-webkit-scrollbar {
  width: 6px;
}

.growth-page::-webkit-scrollbar-track {
  background: transparent;
}

.growth-page::-webkit-scrollbar-thumb {
  background: rgba(139, 124, 246, 0.18);
  border-radius: 999px;
}

.growth-grid {
  display: grid;
  grid-template-columns: 1.55fr 1fr;
  gap: 24px;
}

.insights-grid {
  grid-column: 1 / -1;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 24px;
}

.insights-grid > * {
  min-height: 260px;
}

.growth-footer {
  text-align: center;
  color: var(--muted);
  margin: 24px 0 0;
  font-size: 14px;
}

@media (max-width: 1180px) {
  .stats-grid,
  .growth-grid {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 760px) {
  .stats-grid,
  .growth-grid {
    grid-template-columns: 1fr;
  }
}
</style>
