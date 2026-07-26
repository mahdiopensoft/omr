import type { OmrSheetConfig } from '../types';
import { PAPER_SIZES } from '../types';

/**
 * Preset — "Medical Admission Question Paper 2024-25" (red theme, 100 questions).
 * A4, 4 answer columns × 25 rows. Header has Roll No. (8 digits) left,
 * title + Set Code barcode + QR center, Reg No. (8 digits) right.
 *
 * Every value is in mm. Change anything (columns, bubble size, positions)
 * and the whole sheet re-lays out.
 */
export const medicalAdmission2024: OmrSheetConfig = {
  paper: PAPER_SIZES.A4,
  safeMargin: 6,
  theme: {
    primary: '#b21b2c',
    bubble: '#b21b2c',
    rowTint: '#fbe9ec',
    text: '#1a1a1a',
    fontFamily: '"Helvetica Neue", Arial, sans-serif',
    displayFontFamily: '"Times New Roman", "Liberation Serif", serif',
  },
  title: {
    text: 'Medical Admission Question Paper 2024-25',
    subtitle: 'Medical Standard Multipurpose Question',
    rect: { x: 55, y: 8, width: 100, height: 10 },
  },
  digitGrids: [
    {
      title: 'Roll No.',
      columns: 8,
      rect: { x: 8, y: 24, width: 44, height: 52 },
      showInputBoxes: true,
    },
    {
      title: 'Reg No.',
      columns: 8,
      rect: { x: 158, y: 24, width: 44, height: 52 },
      showInputBoxes: true,
    },
  ],
  textFields: [],
  codeChoices: [],
  barcodes: [
    {
      value: '1020324',
      rect: { x: 70, y: 26, width: 60, height: 7 },
      format: 'CODE128',
      displayValue: true,
    },
  ],
  qrs: [
    {
      value: 'https://exam.example.com/s/1020324',
      rect: { x: 116, y: 42, width: 18, height: 18 },
      ecc: 'M',
    },
  ],
  instructions: [
    {
      title: undefined,
      items: [
        '* পরীক্ষার্থীদের জন্য নির্দেশনাবলী পত্রের পৃষ্ঠায় বর্ণিত রয়েছে।',
        '* Roll No. ও Reg No. নির্দিষ্ট ঘরে ইংরেজিতে লিখে সংশ্লিষ্ট বৃত্তগুলো ভরাট করতে হবে।',
        '* যদি কোনো প্রকার ঘষামাজা / কাটাকাটি করলে উত্তরপত্র বাতিল বলে গণ্য হবে।',
      ],
      rect: { x: 55, y: 63, width: 60, height: 14 },
      fontSizeMm: 1.9,
    },
    {
      items: ['OMR উত্তর পত্র'],
      rect: { x: 76, y: 37, width: 26, height: 5 },
      fontSizeMm: 2.4,
    },
  ],
  answers: {
    totalQuestions: 100,
    columns: 4,
    options: ['A', 'B', 'C', 'D'],
    rect: { x: 8, y: 84, width: 194, height: 200 },
    bubbleRadius: 1.9,
    rowHeight: 8,
    optionSpacing: 7.5,
    columnGutter: 3,
    qNoWidth: 10,
    columnHeader: 'Answer',
  },
  cornerFiducials: true,
  timingMarks: {
    edges: [],
    count: 0,
    markWidth: 0,
    markHeight: 0,
    inset: 0,
    topOffset: 0,
    bottomOffset: 0,
  },
  footer: {
    text: 'Tech Support: testiphy.com',
    align: 'right',
    y: 294,
    fontSizeMm: 2.6,
  },
};
