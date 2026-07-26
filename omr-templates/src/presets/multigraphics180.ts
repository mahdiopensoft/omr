import type { OmrSheetConfig } from '../types';
import { PAPER_SIZES } from '../types';

/**
 * Preset — "Multigraphics Group Sample OMR Sheet" (magenta theme, 180 questions).
 * A4, 4 answer columns × 45 rows.
 *
 * Header: Roll Number (5 digits) + Student Name + Test Booklet Code (P/Q/R/S)
 * + Name of Exam + Date of Exam + Class in Which Studying + vertical barcode.
 * Timing marks on both vertical edges for scanner alignment.
 */
export const multigraphics180: OmrSheetConfig = {
  paper: PAPER_SIZES.A4,
  safeMargin: 5,
  theme: {
    primary: '#e6197f',
    bubble: '#e6197f',
    rowTint: '#fde3ef',
    text: '#1a1a1a',
    fontFamily: '"Helvetica Neue", Arial, sans-serif',
    displayFontFamily: 'Arial, "Liberation Sans", sans-serif',
  },
  brand: {
    text: 'MULTIGRAPHICS GROUP',
    subtitle:
      'A-86, DDA SHEDS, OKHLA INDUSTRIAL AREA PHASE – 2, | New Delhi, 110020 | +91 9811211828, 7827946435',
    rect: { x: 15, y: 4, width: 180, height: 9 },
  },
  title: {
    text: 'SAMPLE OMR SHEET',
    rect: { x: 55, y: 15, width: 100, height: 6 },
  },
  digitGrids: [
    {
      title: 'Roll Number',
      columns: 5,
      rect: { x: 15, y: 34, width: 35, height: 52 },
      showInputBoxes: true,
    },
  ],
  textFields: [
    {
      label: "Student's Name:",
      rect: { x: 53, y: 34, width: 140, height: 6 },
      dotted: true,
    },
    {
      label: 'NAME OF EXAM (Topic):',
      rect: { x: 93, y: 52, width: 55, height: 6 },
      dotted: true,
    },
    { label: 'Batch Time', rect: { x: 93, y: 68, width: 55, height: 6 }, dotted: true },
    { label: "Student's Sign", rect: { x: 15, y: 288, width: 70, height: 6 } },
    {
      label: "Invigilator's Name & Sign",
      rect: { x: 100, y: 288, width: 90, height: 6 },
    },
  ],
  codeChoices: [
    {
      label: 'Test Booklet Code',
      choices: ['P', 'Q', 'R', 'S'],
      rect: { x: 53, y: 46, width: 32, height: 4 },
      bubbleRadius: 1.7,
    },
    {
      label: 'CLASS IN WHICH STUDYING',
      choices: ['XI', 'XII', 'NEET/CET', 'Reapeter'],
      rect: { x: 152, y: 60, width: 40, height: 4 },
      bubbleRadius: 1.5,
    },
    {
      label: 'DATE OF EXAM (DD/MM/YY)',
      choices: ['D', 'D', 'M', 'M', 'Y', 'Y'],
      rect: { x: 152, y: 46, width: 40, height: 4 },
      bubbleRadius: 1.4,
    },
  ],
  barcodes: [
    {
      value: '41123001',
      rect: { x: 194, y: 34, width: 6, height: 42 },
      format: 'CODE128',
      displayValue: false,
      rotate: 90,
    },
  ],
  qrs: [],
  instructions: [
    {
      title: 'Instructions',
      items: [
        '1. Use Blue/Ball Fine Tip Ball Point Pen only.',
        '2. Do not make any stray marks on this sheet.',
        '3. Do not fold the response sheet.',
        '4. For making response, darken appropriate oval in the choice as shown.',
      ],
      rect: { x: 15, y: 22, width: 130, height: 10 },
      fontSizeMm: 1.9,
    },
    {
      title: 'Correct / Wrong Method',
      items: ['Correct: ● only. Avoid ✓, ✗, half-fill.'],
      rect: { x: 148, y: 22, width: 47, height: 10 },
      fontSizeMm: 1.9,
    },
  ],
  answers: {
    totalQuestions: 180,
    columns: 4,
    options: ['A', 'B', 'C', 'D'],
    rect: { x: 12, y: 92, width: 186, height: 190 },
    bubbleRadius: 1.5,
    rowHeight: 4.22,
    optionSpacing: 5.2,
    columnGutter: 3,
    qNoWidth: 8,
    columnHeader: 'Responses',
  },
  cornerFiducials: true,
  timingMarks: {
    edges: ['left', 'right'],
    count: 46,
    markWidth: 3,
    markHeight: 2.3,
    inset: 2,
    topOffset: 92,
    bottomOffset: 15,
  },
  footer: {
    text: '',
    align: 'center',
    y: 296,
  },
};
