<template>
  <section v-if="decision" class="decision-panel" aria-label="本轮陪伴策略">
    <button class="decision-summary" type="button" :aria-expanded="expanded" @click="expanded = !expanded">
      <span class="strategy-icon"><Compass /></span>
      <span class="strategy-copy">
        <span class="strategy-title">{{ strategy.title }}</span>
        <span class="strategy-description">{{ strategy.description }}</span>
      </span>
      <span class="decision-meta">{{ memoryLabel }}</span>
      <ArrowDown class="expand-icon" :class="{ expanded }" />
    </button>
    <div v-if="expanded" class="decision-details">
      <div><span>对话阶段</span><strong>{{ stageLabel }}</strong></div>
      <div><span>记忆参考</span><strong>{{ memoryLabel }}</strong></div>
      <div><span>回应节奏</span><strong>{{ rhythmLabel }}</strong></div>
      <div><span>安全状态</span><strong>{{ safetyLabel }}</strong></div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { ArrowDown, Compass } from '@element-plus/icons-vue'
import type { AgentDecisionSummary } from '../../api/chat'

const props = defineProps<{ decision: AgentDecisionSummary | null }>()
const expanded = ref(false)

const strategies: Record<string, { title: string; description: string }> = {
  listen: { title: '这一轮先倾听', description: '接住你刚才表达的感受，不急着分析或建议' },
  clarify: { title: '温和确认重点', description: '只澄清一个关键信息，避免连续追问' },
  explore: { title: '陪你继续展开', description: '沿着当前话题多了解一点' },
  support: { title: '一起寻找办法', description: '提供少量、可选择的支持方向' },
  revisit: { title: '自然回访近况', description: '轻轻带回之前尚未结束的话题' },
  safety: { title: '优先保障安全', description: '暂停普通陪聊，提供更及时的支持引导' },
}

const strategy = computed(() => strategies[props.decision?.response_strategy ?? 'listen'] ?? strategies.listen)
const stageLabel = computed(() => ({
  opening: '开始交流', listening: '倾听中', exploring: '继续了解', supporting: '提供支持',
  closing: '阶段收束', safety: '安全支持',
}[props.decision?.conversation_stage ?? 'opening'] ?? '自然交流'))
const memoryLabel = computed(() => props.decision?.selected_memory_ids.length ? '参考了相关记忆' : '未使用记忆')
const rhythmLabel = computed(() => {
  const delay = props.decision?.voice_delay_ms ?? 1200
  return delay <= 700 ? '及时回应' : delay >= 1700 ? '舒缓回应' : '自然回应'
})
const safetyLabel = computed(() => (props.decision?.risk_level ?? 0) >= 3 ? '需要优先关注' : '日常陪伴')
</script>

<style scoped>
.decision-panel {
  border: 1px solid var(--border);
  border-radius: 8px;
  background: color-mix(in srgb, var(--surface) 94%, #dff3ea);
  margin-bottom: 14px;
}

.decision-summary {
  width: 100%;
  min-height: 60px;
  display: grid;
  grid-template-columns: 36px minmax(0, 1fr) auto 20px;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  border: 0;
  background: transparent;
  color: var(--text);
  text-align: left;
  cursor: pointer;
}

.strategy-icon {
  width: 34px;
  height: 34px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  color: #2f7d69;
  background: rgba(76, 175, 145, 0.14);
}

.strategy-icon :deep(svg), .expand-icon { width: 18px; height: 18px; }
.strategy-copy { min-width: 0; display: grid; gap: 2px; }
.strategy-title { font-size: 14px; font-weight: 700; color: var(--text-heading); }
.strategy-description { overflow: hidden; color: var(--muted); font-size: 12px; text-overflow: ellipsis; white-space: nowrap; }
.decision-meta { color: var(--muted); font-size: 12px; }
.expand-icon { color: var(--muted); transition: transform 0.15s; }
.expand-icon.expanded { transform: rotate(180deg); }

.decision-details {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  border-top: 1px solid var(--border);
  padding: 10px 14px 12px 62px;
  gap: 14px;
}

.decision-details div { display: grid; gap: 2px; }
.decision-details span { color: var(--muted); font-size: 11px; }
.decision-details strong { color: var(--text); font-size: 13px; font-weight: 650; }

@media (max-width: 720px) {
  .decision-summary { grid-template-columns: 34px minmax(0, 1fr) 18px; gap: 9px; }
  .decision-meta { display: none; }
  .decision-details { grid-template-columns: 1fr 1fr; padding-left: 14px; }
}
</style>
