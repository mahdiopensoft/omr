<script setup lang="ts">
import { computed } from 'vue';
import type { AnswerGridConfig, OmrTheme } from '../types';
import { computeAnswerBubbles } from '../utils/bubbleMap';

const props = defineProps<{
  config: AnswerGridConfig;
  theme: OmrTheme;
}>();

const entries = computed(() => computeAnswerBubbles({ answers: props.config } as any));

const perColumn = computed(() =>
  Math.ceil(props.config.totalQuestions / props.config.columns),
);
const columnWidth = computed(
  () =>
    (props.config.rect.width -
      props.config.columnGutter * (props.config.columns - 1)) /
    props.config.columns,
);

/** Per-column header + row backdrops. */
const columnBlocks = computed(() => {
  const blocks: Array<{
    x: number;
    y: number;
    w: number;
    h: number;
    rows: Array<{ y: number; qStart: number; index: number }>;
  }> = [];
  for (let c = 0; c < props.config.columns; c++) {
    const x =
      props.config.rect.x + c * (columnWidth.value + props.config.columnGutter);
    const rows: Array<{ y: number; qStart: number; index: number }> = [];
    for (let r = 0; r < perColumn.value; r++) {
      const qNum = c * perColumn.value + r + 1;
      if (qNum > props.config.totalQuestions) break;
      rows.push({
        y: props.config.rect.y + r * props.config.rowHeight,
        qStart: qNum,
        index: r,
      });
    }
    blocks.push({
      x,
      y: props.config.rect.y,
      w: columnWidth.value,
      h: rows.length * props.config.rowHeight,
      rows,
    });
  }
  return blocks;
});

const headerHeight = 4;
</script>

<template>
  <g>
    <template v-for="(blk, ci) in columnBlocks" :key="`col-${ci}`">
      <!-- column header ("Q No." | "Answer") -->
      <rect
        :x="blk.x"
        :y="blk.y - headerHeight"
        :width="blk.w"
        :height="headerHeight"
        :fill="theme.rowTint"
        :stroke="theme.primary"
        stroke-width="0.3"
      />
      <text
        :x="blk.x + config.qNoWidth / 2"
        :y="blk.y - headerHeight / 2 + 1"
        text-anchor="middle"
        :fill="theme.primary"
        :font-family="theme.displayFontFamily"
        font-weight="700"
        font-size="2.3"
      >Q No.</text>
      <text
        :x="blk.x + config.qNoWidth + (blk.w - config.qNoWidth) / 2"
        :y="blk.y - headerHeight / 2 + 1"
        text-anchor="middle"
        :fill="theme.primary"
        :font-family="theme.displayFontFamily"
        font-weight="700"
        font-size="2.3"
      >{{ config.columnHeader ?? 'Answer' }}</text>

      <!-- alternating row tint -->
      <rect
        v-for="row in blk.rows"
        :key="`rt-${ci}-${row.index}`"
        v-show="row.index % 2 === 1"
        :x="blk.x"
        :y="row.y"
        :width="blk.w"
        :height="config.rowHeight"
        :fill="theme.rowTint"
      />

      <!-- outer column border -->
      <rect
        :x="blk.x"
        :y="blk.y"
        :width="blk.w"
        :height="blk.h"
        fill="none"
        :stroke="theme.primary"
        stroke-width="0.35"
      />
      <!-- vertical separator between Q No. and answers -->
      <line
        :x1="blk.x + config.qNoWidth"
        :y1="blk.y - headerHeight"
        :x2="blk.x + config.qNoWidth"
        :y2="blk.y + blk.h"
        :stroke="theme.primary"
        stroke-width="0.3"
      />

      <!-- horizontal row separators (thin) -->
      <line
        v-for="row in blk.rows"
        :key="`hs-${ci}-${row.index}`"
        v-show="row.index > 0"
        :x1="blk.x"
        :y1="row.y"
        :x2="blk.x + blk.w"
        :y2="row.y"
        :stroke="theme.primary"
        stroke-width="0.15"
        stroke-opacity="0.6"
      />

      <!-- Q No. labels -->
      <text
        v-for="row in blk.rows"
        :key="`ql-${ci}-${row.index}`"
        :x="blk.x + config.qNoWidth - 1.2"
        :y="row.y + config.rowHeight / 2 + 1"
        text-anchor="end"
        :fill="theme.text"
        :font-family="theme.displayFontFamily"
        font-weight="700"
        font-size="2.5"
      >{{ row.qStart }}</text>
    </template>

    <!-- bubbles -->
    <template v-for="entry in entries" :key="`q-${entry.question}`">
      <g v-for="opt in entry.options" :key="`${entry.question}-${opt.label}`">
        <circle
          :cx="opt.cx"
          :cy="opt.cy"
          :r="opt.r"
          fill="none"
          :stroke="theme.bubble"
          stroke-width="0.3"
        />
        <text
          :x="opt.cx"
          :y="opt.cy + opt.r * 0.42"
          text-anchor="middle"
          :fill="theme.text"
          :font-family="theme.fontFamily"
          :font-size="opt.r * 1.05"
        >{{ opt.label }}</text>
      </g>
    </template>
  </g>
</template>

<script lang="ts">
export default { name: 'OmrBubbleGrid' };
</script>
