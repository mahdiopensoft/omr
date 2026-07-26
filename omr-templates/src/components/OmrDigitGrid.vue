<script setup lang="ts">
import { computed } from 'vue';
import type { DigitGridConfig, OmrTheme } from '../types';
import { computeDigitBubbles } from '../utils/bubbleMap';

const props = defineProps<{
  config: DigitGridConfig;
  bubbleRadius: number;
  theme: OmrTheme;
}>();

const columns = computed(() =>
  computeDigitBubbles(props.config, props.bubbleRadius),
);

const inputBoxHeight = 6;
const boxes = computed(() => {
  if (!props.config.showInputBoxes) return [];
  const colW = props.config.rect.width / props.config.columns;
  return Array.from({ length: props.config.columns }, (_, i) => ({
    x: props.config.rect.x + i * colW + colW * 0.15,
    y: props.config.rect.y,
    w: colW * 0.7,
    h: inputBoxHeight - 1,
  }));
});
</script>

<template>
  <g>
    <!-- frame -->
    <rect
      :x="config.rect.x - 1.2"
      :y="config.rect.y - 4.5"
      :width="config.rect.width + 2.4"
      :height="config.rect.height + 5.5"
      fill="none"
      :stroke="theme.primary"
      stroke-width="0.35"
      rx="0.6"
    />
    <!-- title strip -->
    <rect
      :x="config.rect.x - 1.2"
      :y="config.rect.y - 4.5"
      :width="config.rect.width + 2.4"
      height="3.8"
      :fill="theme.rowTint"
    />
    <text
      :x="config.rect.x + config.rect.width / 2"
      :y="config.rect.y - 1.7"
      :fill="theme.primary"
      text-anchor="middle"
      :font-family="theme.displayFontFamily"
      font-weight="700"
      font-size="2.6"
    >{{ config.title }}</text>

    <!-- input boxes (blank) -->
    <rect
      v-for="(b, i) in boxes"
      :key="`ib-${i}`"
      :x="b.x"
      :y="b.y"
      :width="b.w"
      :height="b.h"
      fill="none"
      :stroke="theme.primary"
      stroke-width="0.3"
    />

    <!-- digit bubbles -->
    <template v-for="(col, ci) in columns" :key="`c-${ci}`">
      <g v-for="(b, ri) in col" :key="`b-${ci}-${ri}`">
        <circle
          :cx="b.cx"
          :cy="b.cy"
          :r="b.r"
          fill="none"
          :stroke="theme.bubble"
          stroke-width="0.28"
        />
        <text
          :x="b.cx"
          :y="b.cy + b.r * 0.42"
          text-anchor="middle"
          :fill="theme.text"
          :font-family="theme.fontFamily"
          :font-size="b.r * 1.05"
        >{{ b.label }}</text>
      </g>
    </template>
  </g>
</template>

<script lang="ts">
export default { name: 'OmrDigitGrid' };
</script>
