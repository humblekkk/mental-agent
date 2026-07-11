<template>
  <div ref="containerRef" class="virtual-list-container" @scroll="onScroll">
    <div class="virtual-list-spacer" :style="{ height: totalHeight + 'px' }" />
    <div class="virtual-list-content" :style="{ transform: `translateY(${offsetY}px)` }">
      <slot
        v-for="(item, index) in visibleItems"
        :key="getItemKey(item, startIndex + index)"
        :item="item"
        :index="startIndex + index"
      />
    </div>
  </div>
</template>

<script setup lang="ts" generic="T">
import { computed, ref, onMounted, onUnmounted } from 'vue'

const props = withDefaults(
  defineProps<{
    items: T[]
    itemHeight: number
    buffer?: number
    keyField?: string
  }>(),
  { buffer: 5, keyField: 'id' },
)

const containerRef = ref<HTMLElement | null>(null)
const scrollTop = ref(0)
const containerHeight = ref(0)

let resizeObserver: ResizeObserver | null = null

const totalHeight = computed(() => props.items.length * props.itemHeight)

const startIndex = computed(() => {
  const idx = Math.floor(scrollTop.value / props.itemHeight)
  return Math.max(0, idx - props.buffer)
})

const endIndex = computed(() => {
  const idx = Math.ceil((scrollTop.value + containerHeight.value) / props.itemHeight)
  return Math.min(props.items.length, idx + props.buffer)
})

const visibleItems = computed(() => {
  return props.items.slice(startIndex.value, endIndex.value)
})

const offsetY = computed(() => startIndex.value * props.itemHeight)

function getItemKey(item: T, index: number): string | number {
  if (props.keyField && typeof item === 'object' && item !== null) {
    const val = (item as Record<string, unknown>)[props.keyField]
    if (val !== undefined) return String(val)
  }
  return index
}

function onScroll() {
  if (containerRef.value) {
    scrollTop.value = containerRef.value.scrollTop
  }
}

onMounted(() => {
  if (containerRef.value) {
    containerHeight.value = containerRef.value.clientHeight
    resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        containerHeight.value = entry.contentRect.height
      }
    })
    resizeObserver.observe(containerRef.value)
  }
})

onUnmounted(() => {
  resizeObserver?.disconnect()
})
</script>

<style scoped>
.virtual-list-container {
  overflow-y: auto;
  overflow-x: hidden;
  position: relative;
  min-height: 0;
  scrollbar-width: thin;
  scrollbar-color: rgba(139, 124, 246, 0.22) transparent;
}

.virtual-list-container::-webkit-scrollbar {
  width: 6px;
}

.virtual-list-container::-webkit-scrollbar-track {
  background: transparent;
}

.virtual-list-container::-webkit-scrollbar-thumb {
  background: rgba(139, 124, 246, 0.18);
  border-radius: 999px;
}

.virtual-list-spacer {
  pointer-events: none;
}

.virtual-list-content {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
}
</style>
