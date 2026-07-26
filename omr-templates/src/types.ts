/**
 * OMR template types. Every measurement is in millimetres (mm).
 * A4 = 210 × 297 mm. Letter = 215.9 × 279.4 mm.
 */

export type Mm = number;

export interface PaperSize {
  width: Mm;
  height: Mm;
}

export const PAPER_SIZES = {
  A4: { width: 210, height: 297 },
  A5: { width: 148, height: 210 },
  Letter: { width: 215.9, height: 279.4 },
  Legal: { width: 215.9, height: 355.6 },
} as const satisfies Record<string, PaperSize>;

/** Visual/theming tokens. All colors are CSS color strings. */
export interface OmrTheme {
  /** Main frame / grid line color (e.g. red for Medical, magenta for Multigraphics). */
  primary: string;
  /** Bubble outline color; usually same as primary. */
  bubble: string;
  /** Row/column tint used behind answer rows for readability. */
  rowTint: string;
  /** Text color for numbers and small labels. */
  text: string;
  /** Body font family (must be available on the print machine). */
  fontFamily: string;
  /** Bold display font for headers. */
  displayFontFamily: string;
}

/** A single bubble (used both for rendering and for AI grading coordinates). */
export interface BubbleSpec {
  /** e.g. "A", "B", "0"–"9". */
  label: string;
  /** center X in mm from page top-left. */
  cx: Mm;
  /** center Y in mm from page top-left. */
  cy: Mm;
  /** radius in mm. */
  r: Mm;
}

/** Rectangle placement for any header block, all in mm. */
export interface Rect {
  x: Mm;
  y: Mm;
  width: Mm;
  height: Mm;
}

/** Roll No / Reg No / any labeled vertical digit column stack. */
export interface DigitGridConfig {
  /** Title shown above the grid (e.g. "Roll No.", "Roll Number", "Reg No."). */
  title: string;
  /** Number of digit columns. */
  columns: number;
  /** Digits to render vertically in each column (default 0..9). */
  digits?: string[];
  /** Placement rectangle. Bubbles are auto-fit inside. */
  rect: Rect;
  /** Show the small input boxes above the digit stack (like the reference sheets). */
  showInputBoxes?: boolean;
}

/** Answers grid: columns × rows of question rows, each with N option bubbles. */
export interface AnswerGridConfig {
  /** Total number of questions. */
  totalQuestions: number;
  /** How many parallel columns of question rows. */
  columns: number;
  /** Options per question, e.g. ["A","B","C","D"]. */
  options: string[];
  /** Placement rectangle for the entire multi-column answers block. */
  rect: Rect;
  /** Bubble radius in mm. */
  bubbleRadius: Mm;
  /** Vertical distance between two question rows in mm. */
  rowHeight: Mm;
  /** Distance between two option bubbles inside one row. */
  optionSpacing: Mm;
  /** Horizontal gutter between question columns. */
  columnGutter: Mm;
  /** Width reserved for the "Q No." label on the left of every row. */
  qNoWidth: Mm;
  /** Optional column header label repeated above every column (default "Answer"). */
  columnHeader?: string;
}

/** Free-form text / signature field. */
export interface TextField {
  label: string;
  rect: Rect;
  /** Optional dotted line style for handwriting. */
  dotted?: boolean;
}

/** Set-code / booklet-code style choice-of-one row. */
export interface CodeChoiceField {
  label: string;
  /** Labels of the choices, e.g. ["11","22","33","44"] or ["P","Q","R","S"]. */
  choices: string[];
  rect: Rect;
  bubbleRadius: Mm;
}

/** Barcode block. */
export interface BarcodeField {
  value: string;
  rect: Rect;
  /** Code128 by default; kept as string for future formats. */
  format?: 'CODE128' | 'CODE39' | 'EAN13';
  /** Show numeric text below bars. */
  displayValue?: boolean;
  /** Rotate 0 or 90 (for vertical barcodes like the Multigraphics sample). */
  rotate?: 0 | 90;
}

/** QR block. */
export interface QrField {
  value: string;
  rect: Rect;
  /** Error correction level. */
  ecc?: 'L' | 'M' | 'Q' | 'H';
}

/** Instructions/notes block (bulleted). */
export interface InstructionsBlock {
  title?: string;
  items: string[];
  rect: Rect;
  fontSizeMm?: number;
}

/** Full sheet configuration. */
export interface OmrSheetConfig {
  paper: PaperSize;
  /** Safe printable margin from every edge. */
  safeMargin: Mm;
  theme: OmrTheme;

  /** Optional big header title (e.g. "Medical Admission Question Paper 2024-25"). */
  title?: {
    text: string;
    subtitle?: string;
    rect: Rect;
  };

  /** Optional brand/logo strip (e.g. "MULTIGRAPHICS GROUP"). */
  brand?: {
    text: string;
    subtitle?: string;
    rect: Rect;
  };

  digitGrids: DigitGridConfig[];
  textFields: TextField[];
  codeChoices: CodeChoiceField[];
  barcodes: BarcodeField[];
  qrs: QrField[];
  instructions: InstructionsBlock[];
  answers: AnswerGridConfig;

  /** Show corner fiducials (◼) for scanner alignment. */
  cornerFiducials?: boolean;
  /** Show left/right edge timing marks (black rectangles). */
  timingMarks?: {
    edges: Array<'left' | 'right'>;
    count: number;
    markWidth: Mm;
    markHeight: Mm;
    inset: Mm;
    topOffset: Mm;
    bottomOffset: Mm;
  };

  /** Footer line, e.g. "Tech Support: testiphy.com". */
  footer?: {
    text: string;
    align: 'left' | 'center' | 'right';
    y: Mm;
    fontSizeMm?: number;
  };
}
