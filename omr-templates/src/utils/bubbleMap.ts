import type { BubbleSpec, OmrSheetConfig } from '../types';

export interface AnswerBubbleMapEntry {
  question: number;
  options: BubbleSpec[];
}

export interface OmrBubbleMap {
  paper: OmrSheetConfig['paper'];
  answers: AnswerBubbleMapEntry[];
  digitGrids: Array<{
    title: string;
    columns: BubbleSpec[][]; // one entry per digit column, each is 0..9 bubbles
  }>;
  codeChoices: Array<{ label: string; bubbles: BubbleSpec[] }>;
}

/**
 * Compute the exact (x, y, r) in millimetres of every markable bubble on the
 * sheet. Use this to feed an AI grader — after aligning the scanned page with
 * the four corner fiducials, each bubble's expected center is deterministic.
 */
export function buildBubbleMap(cfg: OmrSheetConfig): OmrBubbleMap {
  const answers = computeAnswerBubbles(cfg);
  const digitGrids = cfg.digitGrids.map((g) => ({
    title: g.title,
    columns: computeDigitBubbles(g, cfg.answers.bubbleRadius),
  }));
  const codeChoices = cfg.codeChoices.map((c) => ({
    label: c.label,
    bubbles: computeCodeChoiceBubbles(c),
  }));
  return { paper: cfg.paper, answers, digitGrids, codeChoices };
}

export function computeAnswerBubbles(cfg: OmrSheetConfig): AnswerBubbleMapEntry[] {
  const { answers } = cfg;
  const perColumn = Math.ceil(answers.totalQuestions / answers.columns);
  const columnWidth =
    (answers.rect.width - answers.columnGutter * (answers.columns - 1)) / answers.columns;
  const entries: AnswerBubbleMapEntry[] = [];
  for (let q = 1; q <= answers.totalQuestions; q++) {
    const idx = q - 1;
    const col = Math.floor(idx / perColumn);
    const row = idx % perColumn;
    const colX = answers.rect.x + col * (columnWidth + answers.columnGutter);
    const rowY = answers.rect.y + row * answers.rowHeight + answers.rowHeight / 2;
    const bubblesStartX = colX + answers.qNoWidth + answers.optionSpacing / 2;
    const options: BubbleSpec[] = answers.options.map((label, i) => ({
      label,
      cx: bubblesStartX + i * answers.optionSpacing,
      cy: rowY,
      r: answers.bubbleRadius,
    }));
    entries.push({ question: q, options });
  }
  return entries;
}

export function computeDigitBubbles(
  g: import('../types').DigitGridConfig,
  bubbleR: number,
): BubbleSpec[][] {
  const digits = g.digits ?? ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9'];
  const inputBoxHeight = g.showInputBoxes ? 6 : 0;
  const usableH = g.rect.height - inputBoxHeight;
  const rowH = usableH / digits.length;
  const colW = g.rect.width / g.columns;
  const cols: BubbleSpec[][] = [];
  for (let c = 0; c < g.columns; c++) {
    const cx = g.rect.x + colW * c + colW / 2;
    const bubbles: BubbleSpec[] = digits.map((d, i) => ({
      label: d,
      cx,
      cy: g.rect.y + inputBoxHeight + rowH * i + rowH / 2,
      r: bubbleR,
    }));
    cols.push(bubbles);
  }
  return cols;
}

export function computeCodeChoiceBubbles(
  c: import('../types').CodeChoiceField,
): BubbleSpec[] {
  const spacing = c.rect.width / c.choices.length;
  return c.choices.map((label, i) => ({
    label,
    cx: c.rect.x + spacing * i + spacing / 2,
    cy: c.rect.y + c.rect.height / 2,
    r: c.bubbleRadius,
  }));
}
