# OMR Templates — Vue 3 + Vite + TypeScript

Production-ready, print-accurate OMR (Optical Mark Recognition) answer-sheet
templates rebuilt from two real reference sheets:

1. **Medical Admission Question Paper 2024-25** — 100 questions, red theme, 4 columns × 25 rows, Roll No + Reg No grids, Set Code barcode, QR code.
2. **Multigraphics Group Sample OMR Sheet** — 180 questions, pink/magenta theme, 4 columns × 45 rows, Roll Number grid, Test Booklet Code, Answer Sheet Type Code (barcode).

## Design principles

- **All coordinates in millimetres.** SVG `viewBox` is `0 0 210 297` (A4) and the outer `<svg>` uses `width="210mm" height="297mm"`. What you see is what prints.
- **No hard-coded layouts.** Everything (paper size, columns, bubble radius, spacing, header fields, barcode/QR positions, colors, fonts) is driven by a typed `OmrSheetConfig`. Two ready presets are shipped; add your own by copying a preset file.
- **SVG-native for print fidelity.** Bubbles, text, grids, alignment marks, barcode, QR are all vector — no raster, no font substitution surprises.
- **Scanner-friendly.**
  - Timing marks on the left/right margins (configurable).
  - Corner fiducials (◼) at the four page corners.
  - Fixed-position anchor blocks (Roll No, barcode) that never shift with content.
  - Safe print margin (default 6 mm) around all machine-readable regions.
- **Fully reusable.** Change question count, options per question (A–E+), columns, bubble size, gutter, colors, fonts, paper size — all via props.

## Install

```bash
npm i jsbarcode qrcode
# or
pnpm add jsbarcode qrcode
```

Then copy `src/` into your project (e.g. `src/omr/`).

## Quick usage

```vue
<script setup lang="ts">
import OmrSheetMedical from '@/omr/components/OmrSheetMedical.vue';
import OmrSheetMultigraphics from '@/omr/components/OmrSheetMultigraphics.vue';
</script>

<template>
  <OmrSheetMedical
    :set-code="'1020324'"
    :qr-data="'https://exam.example.com/s/1020324'"
    year="2024-25"
  />

  <OmrSheetMultigraphics
    student-name=""
    exam-name=""
    barcode-value="41123001"
  />
</template>
```

Or use the generic engine directly with your own preset:

```vue
<script setup lang="ts">
import OmrSheet from '@/omr/components/OmrSheet.vue';
import { medicalAdmission2024 } from '@/omr/presets/medicalAdmission2024';

const config = { ...medicalAdmission2024, questions: 120, columns: 5 };
</script>

<template>
  <OmrSheet :config="config" />
</template>
```

## Printing

Import `styles/print.css` once in your app entry:

```ts
import '@/omr/styles/print.css';
```

Then `Ctrl/Cmd+P` on any page containing an `<OmrSheet>` prints at exact 1:1
scale on A4 with zero margins. Make sure the browser print dialog is set to:

- Paper: **A4**
- Margins: **None**
- Scale: **100 %** (uncheck "Fit to page")
- Background graphics: **On**

## AI grading notes

Because every bubble has a stable (x, y, r) in mm derived from the same
config, you can export the exact bubble grid alongside the printed sheet:

```ts
import { buildBubbleMap } from '@/omr/utils/bubbleMap';
import { medicalAdmission2024 } from '@/omr/presets/medicalAdmission2024';

const map = buildBubbleMap(medicalAdmission2024);
// map.answers[0] === { question: 1, options: [{ label: 'A', x, y, r }, ...] }
```

Feed `map` + the scanned page dimensions to your AI grader; it knows where
to look for every bubble in mm, resilient to scan skew if you pre-align
using the four corner fiducials.

## File map

```
src/
  components/
    OmrSheet.vue                     generic renderer
    OmrSheetMedical.vue              red 100-Q preset wrapper
    OmrSheetMultigraphics.vue        pink 180-Q preset wrapper
    OmrBubbleGrid.vue                answers grid (columns × rows)
    OmrDigitGrid.vue                 vertical digit-column (Roll No / Reg No)
    OmrAlignmentMarks.vue            fiducials + timing marks
    OmrBarcode.vue                   Code128 SVG barcode
    OmrQrCode.vue                    QR code SVG
  composables/
    useBarcode.ts
    useQrCode.ts
  presets/
    medicalAdmission2024.ts
    multigraphics180.ts
  utils/
    bubbleMap.ts                     coordinate export for AI grading
    mm.ts                            unit helpers
  types.ts
  styles/print.css
example/
  App.vue                            side-by-side preview
```
