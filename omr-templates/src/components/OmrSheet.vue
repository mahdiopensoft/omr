<script setup lang="ts">
import { computed } from 'vue';
import type { OmrSheetConfig } from '../types';
import { computeCodeChoiceBubbles } from '../utils/bubbleMap';
import OmrBubbleGrid from './OmrBubbleGrid.vue';
import OmrDigitGrid from './OmrDigitGrid.vue';
import OmrAlignmentMarks from './OmrAlignmentMarks.vue';
import OmrBarcode from './OmrBarcode.vue';
import OmrQrCode from './OmrQrCode.vue';

const props = defineProps<{ config: OmrSheetConfig }>();

const viewBox = computed(
  () => `0 0 ${props.config.paper.width} ${props.config.paper.height}`,
);

const codeChoiceBubbles = computed(() =>
  props.config.codeChoices.map((c) => ({
    field: c,
    bubbles: computeCodeChoiceBubbles(c),
  })),
);

function footerX() {
  const f = props.config.footer!;
  if (f.align === 'left') return props.config.safeMargin;
  if (f.align === 'right') return props.config.paper.width - props.config.safeMargin;
  return props.config.paper.width / 2;
}
function footerAnchor() {
  const f = props.config.footer!;
  return f.align === 'left' ? 'start' : f.align === 'right' ? 'end' : 'middle';
}
</script>

<template>
  <svg
    class="omr-sheet"
    xmlns="http://www.w3.org/2000/svg"
    :width="`${config.paper.width}mm`"
    :height="`${config.paper.height}mm`"
    :viewBox="viewBox"
    shape-rendering="geometricPrecision"
    text-rendering="geometricPrecision"
  >
    <!-- paper background -->
    <rect
      x="0"
      y="0"
      :width="config.paper.width"
      :height="config.paper.height"
      fill="#fff"
    />

    <!-- outer safe-area frame (thin decorative border, inside safe margin) -->
    <rect
      :x="config.safeMargin"
      :y="config.safeMargin"
      :width="config.paper.width - config.safeMargin * 2"
      :height="config.paper.height - config.safeMargin * 2"
      fill="none"
      :stroke="config.theme.primary"
      stroke-width="0.4"
    />
    <!-- decorative dotted inner frame (like the reference sheets) -->
    <rect
      :x="config.safeMargin + 1.2"
      :y="config.safeMargin + 1.2"
      :width="config.paper.width - (config.safeMargin + 1.2) * 2"
      :height="config.paper.height - (config.safeMargin + 1.2) * 2"
      fill="none"
      :stroke="config.theme.primary"
      stroke-width="0.25"
      stroke-dasharray="0.6 0.8"
    />

    <!-- brand strip -->
    <template v-if="config.brand">
      <text
        :x="config.brand.rect.x + config.brand.rect.width / 2"
        :y="config.brand.rect.y + config.brand.rect.height * 0.65"
        text-anchor="middle"
        :fill="config.theme.primary"
        :font-family="config.theme.displayFontFamily"
        font-weight="800"
        :font-size="config.brand.rect.height * 0.72"
        letter-spacing="0.3"
      >{{ config.brand.text }}</text>
      <text
        v-if="config.brand.subtitle"
        :x="config.brand.rect.x + config.brand.rect.width / 2"
        :y="config.brand.rect.y + config.brand.rect.height + 3"
        text-anchor="middle"
        :fill="config.theme.text"
        :font-family="config.theme.fontFamily"
        font-size="2.1"
      >{{ config.brand.subtitle }}</text>
    </template>

    <!-- title -->
    <template v-if="config.title">
      <text
        :x="config.title.rect.x + config.title.rect.width / 2"
        :y="config.title.rect.y + config.title.rect.height * 0.55"
        text-anchor="middle"
        :fill="config.theme.primary"
        :font-family="config.theme.displayFontFamily"
        font-weight="700"
        :font-size="config.title.rect.height * 0.5"
      >{{ config.title.text }}</text>
      <text
        v-if="config.title.subtitle"
        :x="config.title.rect.x + config.title.rect.width / 2"
        :y="config.title.rect.y + config.title.rect.height * 0.95"
        text-anchor="middle"
        :fill="config.theme.text"
        :font-family="config.theme.displayFontFamily"
        font-weight="700"
        :font-size="config.title.rect.height * 0.32"
      >{{ config.title.subtitle }}</text>
    </template>

    <!-- text fields (name, exam name...) -->
    <template v-for="(t, i) in config.textFields" :key="`t-${i}`">
      <text
        :x="t.rect.x"
        :y="t.rect.y + t.rect.height * 0.55"
        :fill="config.theme.primary"
        :font-family="config.theme.displayFontFamily"
        font-weight="700"
        :font-size="Math.min(3.2, t.rect.height * 0.55)"
      >{{ t.label }}</text>
      <line
        :x1="t.rect.x + t.label.length * 1.6 + 2"
        :y1="t.rect.y + t.rect.height * 0.85"
        :x2="t.rect.x + t.rect.width"
        :y2="t.rect.y + t.rect.height * 0.85"
        :stroke="config.theme.primary"
        stroke-width="0.25"
        :stroke-dasharray="t.dotted ? '0.6 0.7' : undefined"
      />
    </template>

    <!-- code choices (Set Code, Test Booklet Code, class in which studying) -->
    <template v-for="(cc, i) in codeChoiceBubbles" :key="`cc-${i}`">
      <rect
        :x="cc.field.rect.x - 1"
        :y="cc.field.rect.y - 4"
        :width="cc.field.rect.width + 2"
        height="3.5"
        :fill="config.theme.rowTint"
        :stroke="config.theme.primary"
        stroke-width="0.3"
      />
      <text
        :x="cc.field.rect.x + cc.field.rect.width / 2"
        :y="cc.field.rect.y - 1.5"
        text-anchor="middle"
        :fill="config.theme.primary"
        :font-family="config.theme.displayFontFamily"
        font-weight="700"
        font-size="2.4"
      >{{ cc.field.label }}</text>
      <rect
        :x="cc.field.rect.x - 1"
        :y="cc.field.rect.y - 0.5"
        :width="cc.field.rect.width + 2"
        :height="cc.field.rect.height + 1"
        fill="none"
        :stroke="config.theme.primary"
        stroke-width="0.3"
      />
      <g v-for="b in cc.bubbles" :key="`${cc.field.label}-${b.label}`">
        <circle
          :cx="b.cx"
          :cy="b.cy"
          :r="b.r"
          fill="none"
          :stroke="config.theme.bubble"
          stroke-width="0.3"
        />
        <text
          :x="b.cx"
          :y="b.cy + b.r * 0.42"
          text-anchor="middle"
          :fill="config.theme.text"
          :font-family="config.theme.fontFamily"
          :font-size="b.r * 1.05"
        >{{ b.label }}</text>
      </g>
    </template>

    <!-- barcodes -->
    <OmrBarcode
      v-for="(b, i) in config.barcodes"
      :key="`bc-${i}`"
      :field="b"
      :color="config.theme.text"
    />

    <!-- QR codes -->
    <OmrQrCode
      v-for="(q, i) in config.qrs"
      :key="`qr-${i}`"
      :field="q"
      :color="config.theme.text"
    />

    <!-- instructions blocks -->
    <template v-for="(ins, i) in config.instructions" :key="`ins-${i}`">
      <rect
        :x="ins.rect.x"
        :y="ins.rect.y"
        :width="ins.rect.width"
        :height="ins.rect.height"
        fill="none"
        :stroke="config.theme.primary"
        stroke-width="0.3"
      />
      <text
        v-if="ins.title"
        :x="ins.rect.x + 1.5"
        :y="ins.rect.y + 3"
        :fill="config.theme.primary"
        :font-family="config.theme.displayFontFamily"
        font-weight="700"
        font-size="2.4"
      >{{ ins.title }}</text>
      <text
        v-for="(item, j) in ins.items"
        :key="`itm-${i}-${j}`"
        :x="ins.rect.x + 1.5"
        :y="ins.rect.y + (ins.title ? 5.5 : 3) + j * ((ins.fontSizeMm ?? 2) + 0.6)"
        :fill="config.theme.text"
        :font-family="config.theme.fontFamily"
        :font-size="ins.fontSizeMm ?? 2"
      >{{ item }}</text>
    </template>

    <!-- digit grids -->
    <OmrDigitGrid
      v-for="(g, i) in config.digitGrids"
      :key="`dg-${i}`"
      :config="g"
      :bubble-radius="config.answers.bubbleRadius"
      :theme="config.theme"
    />

    <!-- answers grid -->
    <OmrBubbleGrid :config="config.answers" :theme="config.theme" />

    <!-- alignment marks (on top) -->
    <OmrAlignmentMarks :config="config" />

    <!-- footer -->
    <text
      v-if="config.footer"
      :x="footerX()"
      :y="config.footer.y"
      :text-anchor="footerAnchor()"
      :fill="config.theme.text"
      :font-family="config.theme.displayFontFamily"
      font-style="italic"
      :font-size="config.footer.fontSizeMm ?? 2.6"
    >{{ config.footer.text }}</text>
  </svg>
</template>

<script lang="ts">
export default { name: 'OmrSheet' };
</script>

<style scoped>
.omr-sheet {
  display: block;
  background: #fff;
}
</style>
