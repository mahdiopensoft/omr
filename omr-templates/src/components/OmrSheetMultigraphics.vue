<script setup lang="ts">
import { computed } from 'vue';
import OmrBarcode from './OmrBarcode.vue';
import type { BarcodeField } from '../types';

const props = withDefaults(
  defineProps<{
    studentName?: string;
    examName?: string;
    barcodeValue?: string;
    studentAnswers?: Record<number, string>;
    answerKey?: Record<number, string>;
    showInspectionOverlay?: boolean;
    hoveredBubbleId?: string;
    aiResults?: Record<number, any>;
    layoutDirection?: 'ltr' | 'rtl';
    bubbleType?: 'letters' | 'numbers';
  }>(),
  {
    studentName: 'أحمد علي عبد الله المحمدي',
    examName: 'الكيمياء العامة - المنهج الوزاري',
    barcodeValue: '9671020324',
    studentAnswers: () => ({}),
    answerKey: () => ({}),
    showInspectionOverlay: false,
    hoveredBubbleId: '',
    aiResults: () => ({}),
  }
);

const emit = defineEmits<{
  (e: 'bubble-click', payload: { questionId: number; choice: string }): void;
  (e: 'bubble-hover', payload: { questionId: number; choice: string; x: number; y: number } | null): void;
}>();

const barcodeField = computed<BarcodeField>(() => ({
  value: props.barcodeValue,
  rect: { x: 15, y: 52, width: 18, height: 32 },
  rotate: 90,
  format: 'CODE128',
  displayValue: false,
}));

function isFilled(qId: number, choice: string): boolean {
  return props.studentAnswers?.[qId] === choice;
}

function handleBubbleClick(qId: number, choice: string) {
  emit('bubble-click', { questionId: qId, choice });
}

function handleBubbleMouseEnter(qId: number, choice: string, cx: number, cy: number) {
  emit('bubble-hover', { questionId: qId, choice, x: cx, y: cy });
}

function handleBubbleMouseLeave() {
  emit('bubble-hover', null);
}
</script>

<template>
  <svg
    class="omr-sheet-yemen"
    xmlns="http://www.w3.org/2000/svg"
    width="210mm"
    height="297mm"
    viewBox="0 0 210 297"
    shape-rendering="geometricPrecision"
    text-rendering="geometricPrecision"
    dir="ltr"
    style="direction: ltr !important;"
  >
    <!-- Paper Background -->
    <rect x="0" y="0" width="210" height="297" fill="#ffffff" />

    <!-- Outer Border Pink -->
    <rect x="6" y="5" width="198" height="291" fill="none" stroke="#e6007e" stroke-width="0.5" />

    <!-- Left & Right Timing Tracks -->
    <g class="timing-tracks">
      <rect
        v-for="i in 46"
        :key="'tt-left-' + i"
        x="2.2"
        :y="34 + (i - 1) * 5.3"
        width="3"
        height="2.5"
        fill="#000000"
      />
      <rect
        v-for="i in 46"
        :key="'tt-right-' + i"
        x="204.8"
        :y="34 + (i - 1) * 5.3"
        width="3"
        height="2.5"
        fill="#000000"
      />
    </g>

    <!-- HEADER LOGO & TITLE -->
    <g class="header-brand">
      <g transform="translate(184, 5.5)">
        <circle cx="9" cy="8" r="7" fill="#ffffff" stroke="#e6007e" stroke-width="0.4" />
        <circle cx="9" cy="8" r="6" fill="none" stroke="#e6007e" stroke-width="0.2" stroke-dasharray="0.8 0.6" />
        <rect x="5" y="4.5" width="8" height="2.3" fill="#ce1126" />
        <rect x="5" y="6.8" width="8" height="2.3" fill="#ffffff" stroke="#e2e8f0" stroke-width="0.1" />
        <rect x="5" y="9.1" width="8" height="2.3" fill="#000000" />
        <text x="9" y="14" font-family="'Cairo', sans-serif" font-weight="bold" font-size="1.4" fill="#e6007e" text-anchor="middle">&#x202B;صنعاء&#x202C;</text>
      </g>

      <text x="100" y="9.5" font-family="'Cairo', sans-serif" font-weight="800" font-size="4" fill="#e6007e" text-anchor="middle">&#x202B;الجمهورية اليمنية — وزارة التعليم العالي والبحث العلمي&#x202C;</text>
      <text x="100" y="14" font-family="'Cairo', sans-serif" font-weight="700" font-size="2.6" fill="#1e293b" text-anchor="middle">&#x202B;جامعة صنعاء — الإدارة العامة للامتحانات والتقويم الآلي&#x202C;</text>
      
      <rect x="40" y="16.2" width="120" height="5" fill="rgba(230, 0, 126, 0.06)" rx="1" stroke="#e6007e" stroke-width="0.25" />
      <text x="100" y="19.8" font-family="'Cairo', sans-serif" font-weight="800" font-size="3" text-anchor="middle" fill="#e6007e">&#x202B;ورقة إجابة التصحيح الضوئي الآلي (OMR ANSWER SHEET)&#x202C;</text>
    </g>

    <!-- INSTRUCTIONS BOX -->
    <g class="instructions-box">
      <rect x="8" y="22.5" width="194" height="13.5" fill="none" stroke="#e6007e" stroke-width="0.35" />
      
      <text x="198" y="25.5" font-family="'Cairo', sans-serif" font-weight="bold" font-size="1.6" fill="#e6007e" text-anchor="end">&#x202B;تعليمات التظليل المعتمدة :&#x202C;</text>
      <text x="198" y="28.2" font-family="'Cairo', sans-serif" font-size="1.2" fill="#000000" text-anchor="end">&#x202B;• تظليل الدوائر بالقلم الرصاص (2B) أو الجاف فقط&#x202C;</text>
      <text x="198" y="30.8" font-family="'Cairo', sans-serif" font-size="1.2" fill="#000000" text-anchor="end">&#x202B;• يمنع طي الورقة أو الشطب أو استخدام المزيّل عليها&#x202C;</text>
      <text x="198" y="33.4" font-family="'Cairo', sans-serif" font-size="1.2" fill="#000000" text-anchor="end">&#x202B;• تظليل أكثر من دائرة للسؤال الواحد يُلغي إجابته&#x202C;</text>

      <line x1="115" y1="22.5" x2="115" y2="36" stroke="#e6007e" stroke-width="0.25" stroke-dasharray="0.8 0.6" />

      <text x="110" y="26.5" font-family="'Cairo', sans-serif" font-weight="bold" font-size="1.3" fill="#e6007e" text-anchor="end">&#x202B;• ظـلّـل الـدائــرة الـمـنـاسـبـة بـالـكـامـل&#x202C;</text>
      <text x="110" y="30" font-family="'Cairo', sans-serif" font-size="1.2" fill="#000000" text-anchor="end">&#x202B;كما هو موضح في نموذج التظليل&#x202C;</text>

      <line x1="75" y1="22.5" x2="75" y2="36" stroke="#e6007e" stroke-width="0.35" />

      <g class="method-table">
        <text x="70" y="25.5" font-family="'Cairo', sans-serif" font-size="1.3" fill="#000000" text-anchor="end">&#x202B;طريقة صحيحة&#x202C;</text>
        <text x="70" y="28.2" font-family="'Cairo', sans-serif" font-size="1.3" fill="#000000" text-anchor="end">&#x202B;طريقة خاطئة&#x202C;</text>
        <text x="70" y="30.9" font-family="'Cairo', sans-serif" font-size="1.3" fill="#000000" text-anchor="end">&#x202B;طريقة خاطئة&#x202C;</text>
        <text x="70" y="33.6" font-family="'Cairo', sans-serif" font-size="1.3" fill="#000000" text-anchor="end">&#x202B;طريقة خاطئة&#x202C;</text>

        <!-- Correct method row -->
        <g>
          <circle cx="38" cy="25" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text x="38" y="25.4" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">1</text>
          <circle cx="30" cy="25" r="1.1" fill="#e6007e" />
          <text x="30" y="25.4" font-size="1.1" text-anchor="middle" fill="#ffffff" font-weight="bold">2</text>
          <circle cx="22" cy="25" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text x="22" y="25.4" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">3</text>
          <circle cx="14" cy="25" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text x="14" y="25.4" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">4</text>
        </g>
        <!-- Wrong method 1 (Checkmark) -->
        <g>
          <circle cx="38" cy="27.7" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text x="38" y="28.1" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">1</text>
          <circle cx="30" cy="27.7" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <path d="M 29.3 27.7 L 29.8 28.3 L 30.8 27.1" stroke="#e6007e" stroke-width="0.3" fill="none" />
          <circle cx="22" cy="27.7" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text x="22" y="28.1" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">3</text>
          <circle cx="14" cy="27.7" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text x="14" y="28.1" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">4</text>
        </g>
        <!-- Wrong method 2 (Half fill) -->
        <g>
          <circle cx="38" cy="30.4" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text x="38" y="30.8" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">1</text>
          <circle cx="30" cy="30.4" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <circle cx="30" cy="30.4" r="0.6" fill="#e6007e" />
          <circle cx="22" cy="30.4" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text x="22" y="30.8" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">3</text>
          <circle cx="14" cy="30.4" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text x="14" y="30.8" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">4</text>
        </g>
        <!-- Wrong method 3 (Cross) -->
        <g>
          <circle cx="38" cy="33.1" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text x="38" y="33.5" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">1</text>
          <circle cx="30" cy="33.1" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <line x1="29.3" y1="32.4" x2="30.7" y2="33.8" stroke="#e6007e" stroke-width="0.3" />
          <line x1="30.7" y1="32.4" x2="29.3" y2="33.8" stroke="#e6007e" stroke-width="0.3" />
          <circle cx="22" cy="33.1" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text x="22" y="33.5" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">3</text>
          <circle cx="14" cy="33.1" r="1.1" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text x="14" y="33.5" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">4</text>
        </g>
      </g>
    </g>

    <!-- ROLL NUMBER BOX -->
    <g class="roll-number-section" transform="translate(162, 38)">
      <rect x="0" y="0" width="40" height="49" fill="none" stroke="#e6007e" stroke-width="0.35" />
      <rect x="0" y="0" width="40" height="9" fill="none" stroke="#e6007e" stroke-width="0.3" />
      
      <text x="38" y="5.5" font-family="'Cairo', sans-serif" font-weight="bold" font-size="1.6" text-anchor="end" fill="#e6007e">&#x202B;رقم الجلوس&#x202C;</text>
      <text x="2" y="5.5" font-family="Arial, sans-serif" font-weight="bold" font-size="1.4" text-anchor="start" fill="#e6007e">(Seat No)</text>

      <g transform="translate(0, 9)">
        <rect v-for="c in 6" :key="'rn-box-' + c" :x="(c - 1) * 6.66" y="0" width="6.66" height="5" fill="none" stroke="#e6007e" stroke-width="0.25" />
      </g>
      <g transform="translate(0, 14)">
        <g v-for="row in 10" :key="'rn-row-' + row">
          <g v-for="col in 6" :key="'rn-b-' + col + '-' + row">
            <circle :cx="(col - 1) * 6.66 + 3.33" :cy="(row - 1) * 3.5 + 1.7" r="1.4" fill="none" stroke="#e6007e" stroke-width="0.25" />
            <text :x="(col - 1) * 6.66 + 3.33" :y="(row - 1) * 3.5 + 2.2" font-family="Arial, sans-serif" font-size="1.4" text-anchor="middle" fill="#e6007e" font-weight="bold">{{ row - 1 }}</text>
          </g>
        </g>
      </g>
    </g>

    <!-- STUDENT & EXAM DETAILS -->
    <g class="student-details-section">
      <rect x="8" y="38" width="150" height="49" fill="none" stroke="#e6007e" stroke-width="0.35" />

      <g transform="translate(156, 43)">
        <text x="0" y="0" font-family="'Cairo', sans-serif" font-weight="bold" font-size="1.8" fill="#e6007e" text-anchor="end">&#x202B;اسم الطالب الرباعي :&#x202C;</text>
      </g>
      <g transform="translate(10, 43)">
        <text x="0" y="0" font-family="Arial, sans-serif" font-size="1.4" fill="#e6007e" text-anchor="start">(Student Name)</text>
      </g>
      
      <line x1="42" y1="45" x2="114" y2="45" stroke="#e6007e" stroke-width="0.35" stroke-dasharray="0.8 0.8" />
      
      <text v-if="props.studentName" x="112" y="44" font-family="'Cairo', sans-serif" font-weight="bold" font-size="2.1" fill="#000000" text-anchor="end">&#x202B;{{ props.studentName }}&#x202C;</text>

      <line x1="8" y1="46.5" x2="158" y2="46.5" stroke="#e6007e" stroke-width="0.3" />

      <!-- SUB-COL 1 (Test Booklet Code) -->
      <g transform="translate(120, 46.5)">
        <rect x="0" y="0" width="36" height="15" fill="none" stroke="#e6007e" stroke-width="0.3" />
        <rect x="0" y="0" width="36" height="7" fill="none" stroke="#e6007e" stroke-width="0.25" />
        
        <text x="34" y="4.5" font-family="'Cairo', sans-serif" font-weight="bold" font-size="1.2" text-anchor="end" fill="#e6007e">&#x202B;رمز النموذج&#x202C;</text>
        <text x="2" y="4.5" font-family="Arial, sans-serif" font-weight="bold" font-size="1.0" text-anchor="start" fill="#e6007e">(Booklet)</text>
        
        <g v-for="(val, idx) in ['11', '22', '33', '44']" :key="'tbc-num-' + idx">
          <circle :cx="4.5 + idx * 9" cy="9.5" r="1.4" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text :x="4.5 + idx * 9" y="9.9" font-family="Arial, sans-serif" font-size="1.1" text-anchor="middle" fill="#e6007e" font-weight="bold">{{ val }}</text>
        </g>
        <g v-for="(val, idx) in ['1', '2', '3', '4']" :key="'tbc-num2-' + idx">
          <circle :cx="4.5 + idx * 9" cy="13.5" r="1.4" fill="none" stroke="#e6007e" stroke-width="0.25" />
          <text :x="4.5 + idx * 9" y="13.9" font-family="Arial, sans-serif" font-size="1.3" text-anchor="middle" fill="#e6007e" font-weight="bold">{{ val }}</text>
        </g>

        <rect x="0" y="16" width="36" height="23.5" fill="none" stroke="#e6007e" stroke-width="0.3" />
        <text x="34" y="19" font-family="'Cairo', sans-serif" font-weight="bold" font-size="1.2" fill="#e6007e" text-anchor="end">&#x202B;تنبيه هام قبل التسليم :&#x202C;</text>
        <text x="34" y="21.5" font-family="'Cairo', sans-serif" font-size="1.0" fill="#000000" text-anchor="end">&#x202B;يجب على الطالب التأكد من&#x202C;</text>
        <text x="34" y="24" font-family="'Cairo', sans-serif" font-size="1.0" fill="#000000" text-anchor="end">&#x202B;تظليل رقم الجلوس ورمز&#x202C;</text>
        <text x="34" y="26.5" font-family="'Cairo', sans-serif" font-size="1.0" fill="#000000" text-anchor="end">&#x202B;النموذج بشكل صحيح ودقيق&#x202C;</text>
        <text x="34" y="29" font-family="'Cairo', sans-serif" font-size="1.0" fill="#000000" text-anchor="end">&#x202B;قبل التوقيع وتسليم الورقة&#x202C;</text>
        <text x="34" y="31.5" font-family="'Cairo', sans-serif" font-size="1.0" fill="#000000" text-anchor="end">&#x202B;للملاحظ بالقاعة الامتحانية&#x202C;</text>
      </g>

      <!-- SUB-COL 2 (Subject Name) -->
      <g transform="translate(82, 46.5)">
        <rect x="0" y="0" width="36" height="22" fill="none" stroke="#e6007e" stroke-width="0.3" />
        <text x="34" y="4.5" font-family="'Cairo', sans-serif" font-weight="bold" font-size="1.4" text-anchor="end" fill="#e6007e">&#x202B;المادة / المقرر&#x202C;</text>
        <text x="2" y="4.5" font-family="Arial, sans-serif" font-weight="bold" font-size="1.1" text-anchor="start" fill="#e6007e">(Subject)</text>
        <line x1="2" y1="11.5" x2="34" y2="11.5" stroke="#e6007e" stroke-width="0.25" stroke-dasharray="0.6 0.8" />
        <line x1="2" y1="16.5" x2="34" y2="16.5" stroke="#e6007e" stroke-width="0.25" stroke-dasharray="0.6 0.8" />
        <line x1="2" y1="21.5" x2="34" y2="21.5" stroke="#e6007e" stroke-width="0.25" stroke-dasharray="0.6 0.8" />
        <text v-if="props.examName" x="34" y="10.5" font-family="'Cairo', sans-serif" font-size="1.2" font-weight="bold" fill="#000000" text-anchor="end">&#x202B;{{ props.examName }}&#x202C;</text>

        <rect x="0" y="23.5" width="36" height="16" fill="none" stroke="#e6007e" stroke-width="0.3" />
        <text x="34" y="28" font-family="'Cairo', sans-serif" font-weight="bold" font-size="1.3" text-anchor="end" fill="#e6007e">&#x202B;فترة الاختبار&#x202C;</text>
        <text x="2" y="28" font-family="Arial, sans-serif" font-weight="bold" font-size="1.1" text-anchor="start" fill="#e6007e">(Shift)</text>
        <line x1="2" y1="36" x2="34" y2="36" stroke="#e6007e" stroke-width="0.25" stroke-dasharray="0.6 0.8" />
      </g>

      <!-- SUB-COL 3 (Date of Exam) -->
      <g transform="translate(44, 46.5)">
        <rect x="0" y="0" width="36" height="15" fill="none" stroke="#e6007e" stroke-width="0.3" />
        <rect x="0" y="0" width="36" height="7" fill="none" stroke="#e6007e" stroke-width="0.3" />
        
        <text x="34" y="4.5" font-family="'Cairo', sans-serif" font-weight="bold" font-size="1.2" text-anchor="end" fill="#e6007e">&#x202B;تاريخ الاختبار&#x202C;</text>
        <text x="2" y="4.5" font-family="Arial, sans-serif" font-weight="bold" font-size="1.0" text-anchor="start" fill="#e6007e">(Date)</text>
        
        <!-- Day (DD) -->
        <text x="7.1" y="9.2" font-family="'Cairo', sans-serif" font-size="0.9" text-anchor="middle" fill="#e6007e">&#x202B;يوم&#x202C; (DD)</text>
        <rect x="3.3" y="10" width="3.8" height="4.5" fill="none" stroke="#e6007e" stroke-width="0.25" />
        <rect x="7.1" y="10" width="3.8" height="4.5" fill="none" stroke="#e6007e" stroke-width="0.25" />
        
        <!-- Month (MM) -->
        <text x="18.0" y="9.2" font-family="'Cairo', sans-serif" font-size="0.9" text-anchor="middle" fill="#e6007e">&#x202B;شهر&#x202C; (MM)</text>
        <rect x="14.2" y="10" width="3.8" height="4.5" fill="none" stroke="#e6007e" stroke-width="0.25" />
        <rect x="18.0" y="10" width="3.8" height="4.5" fill="none" stroke="#e6007e" stroke-width="0.25" />

        <!-- Year (YY) -->
        <text x="28.9" y="9.2" font-family="'Cairo', sans-serif" font-size="0.9" text-anchor="middle" fill="#e6007e">&#x202B;سنة&#x202C; (YY)</text>
        <rect x="25.1" y="10" width="3.8" height="4.5" fill="none" stroke="#e6007e" stroke-width="0.25" />
        <rect x="28.9" y="10" width="3.8" height="4.5" fill="none" stroke="#e6007e" stroke-width="0.25" />

        <rect x="0" y="16" width="36" height="23.5" fill="none" stroke="#e6007e" stroke-width="0.3" />
        <text x="34" y="20.5" font-family="'Cairo', sans-serif" font-weight="bold" font-size="1.2" text-anchor="end" fill="#e6007e">&#x202B;الصف / المستوى&#x202C;</text>
        <text x="2" y="20.5" font-family="Arial, sans-serif" font-weight="bold" font-size="1.0" text-anchor="start" fill="#e6007e">(Class)</text>
        <g v-for="(cls, idx) in ['ثالث ثانوي (علمي)', 'ثالث ثانوي (أدبي)', 'بكالوريوس (جامعي)', 'دراسات عليا']" :key="'cls-' + idx">
          <text :x="34" :y="24.5 + idx * 4" font-family="'Cairo', sans-serif" font-size="1.1" fill="#000000" text-anchor="end">&#x202B;{{ cls }}&#x202C;</text>
          <circle :cx="4" :cy="24 + idx * 4" r="1.2" fill="none" stroke="#e6007e" stroke-width="0.25" />
        </g>
      </g>

      <!-- SUB-COL 4 (Barcode) -->
      <g>
        <rect x="10" y="46.5" width="32" height="39.5" fill="none" stroke="#e6007e" stroke-width="0.3" />
        <text x="40" y="49.5" font-family="'Cairo', sans-serif" font-weight="bold" font-size="1.5" text-anchor="end" fill="#e6007e">&#x202B;رمز تشفير الورقة&#x202C;</text>
        <OmrBarcode :field="barcodeField" color="#000000" />
        <text x="38" y="68" font-family="monospace" font-size="1.8" text-anchor="middle" fill="#000000" transform="rotate(-90, 38, 68)">{{ props.barcodeValue }}</text>
      </g>
    </g>

    <!-- RESPONSES SECTION (4 columns x 45 questions = 180) -->
    <g id="responses-section" transform="translate(8, 88)">
      <g v-for="col in 4" :key="'col-' + col" :transform="`translate(${props.layoutDirection === 'ltr' ? (col - 1) * 49 : (4 - col) * 49}, 0)`">
        <!-- Outer Column Border -->
        <rect x="0" y="0" width="46" height="195" fill="none" stroke="#e5127d" stroke-width="0.26" />
        
        <!-- HEADER SECTION -->
        <rect x="0" y="0" width="46" height="6" fill="#fde7f1" />
        <line x1="0" y1="6" x2="46" y2="6" stroke="#e5127d" stroke-width="0.26" />
        
        <!-- Header Texts -->
        <text :x="props.layoutDirection === 'ltr' ? 5 : 41" y="4.2" font-family="sans-serif" font-weight="bold" font-size="2.6" text-anchor="middle" fill="#e5127d">Q.No</text>
        <text :x="props.layoutDirection === 'ltr' ? 28 : 18" y="4.2" font-family="sans-serif" font-weight="bold" font-size="2.6" text-anchor="middle" fill="#e5127d">Answer</text>

        <g transform="translate(0, 6)">
          <!-- Draw Zebra Striping Backgrounds FIRST -->
          <g v-for="row in 45" :key="'bg-' + col + '-' + row">
            <rect
              v-if="row % 2 === 0"
              x="0" :y="(row - 1) * 4.2"
              width="46" height="4.2"
              fill="#fde7f1"
            />
          </g>

          <!-- Draw Horizontal Separator Lines -->
          <g v-for="row in 44" :key="'hline-' + col + '-' + row">
            <line
              x1="0" :y1="row * 4.2"
              x2="46" :y2="row * 4.2"
              stroke="#e5127d" stroke-width="0.26"
            />
          </g>

          <!-- Draw Vertical Separator Line AFTER background -->
          <line :x1="props.layoutDirection === 'ltr' ? 10 : 36" y1="-6" :x2="props.layoutDirection === 'ltr' ? 10 : 36" y2="189" stroke="#e5127d" stroke-width="0.26" />

          <g v-for="row in 45" :key="'q-row-' + col + '-' + row">
            <!-- Question number (left side) -->
            <text
              :x="props.layoutDirection === 'ltr' ? 5 : 41"
              :y="(row - 1) * 4.2 + 2.8"
              font-family="sans-serif"
              font-weight="bold"
              font-size="2.6"
              text-anchor="middle"
              fill="#1a1a1a"
            >{{ (col - 1) * 45 + row }}</text>

            <g v-for="(optNum, optIdx) in ['1', '2', '3', '4']" :key="'q-opt-' + row + '-' + optNum">
              <!-- Inspection overlay: safe zone -->
              <circle
                v-if="props.showInspectionOverlay"
                :cx="props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)"
                :cy="(row - 1) * 4.2 + 2.1"
                r="1.7"
                fill="none"
                stroke="#22c55e"
                stroke-width="0.12"
                stroke-dasharray="0.3 0.3"
              />
              <!-- Inspection overlay: expanded zone -->
              <circle
                v-if="props.showInspectionOverlay"
                :cx="props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)"
                :cy="(row - 1) * 4.2 + 2.1"
                r="3.2"
                fill="none"
                stroke="#f59e0b"
                stroke-width="0.1"
                stroke-dasharray="0.3 0.3"
              />

              <!-- Main bubble circle -->
              <circle
                :cx="props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)"
                :cy="(row - 1) * 4.2 + 2.1"
                r="1.7"
                :fill="isFilled((col - 1) * 45 + row, optNum) ? '#e5127d' : 'none'"
                stroke="#e5127d"
                stroke-width="0.26"
                style="cursor: pointer"
                @click="handleBubbleClick((col - 1) * 45 + row, optNum)"
                @mouseenter="handleBubbleMouseEnter((col - 1) * 45 + row, optNum, (8 + (props.layoutDirection === 'ltr' ? (col - 1) * 49 : (4 - col) * 49) + (props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9))), (88 + 6 + (row - 1) * 4.2 + 2.1))"
                @mouseleave="handleBubbleMouseLeave"
              />
              <!-- Choice number label -->
              <text
                :x="props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)"
                :y="(row - 1) * 4.2 + 2.8"
                font-family="sans-serif"
                font-weight="bold"
                font-size="2.2"
                text-anchor="middle"
                :fill="isFilled((col - 1) * 45 + row, optNum) ? '#ffffff' : '#e5127d'"
                style="pointer-events: none"
              >{{ props.bubbleType === 'numbers' ? optNum : ['A', 'B', 'C', 'D'][optIdx] }}</text>
              
              <!-- AI Verification & Grading Overlay -->
              <g v-if="props.aiResults && props.aiResults[(col - 1) * 45 + row]">
                <!-- Scratched/Crossed Overlay -->
                <g v-if="isFilled((col - 1) * 45 + row, optNum) && props.aiResults[(col - 1) * 45 + row].aiStatus === 'CROSSED'">
                  <line :x1="(props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)) - 1.4" :y1="(row - 1) * 4.2 + 2.1 - 1.4" :x2="(props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)) + 1.4" :y2="(row - 1) * 4.2 + 2.1 + 1.4" stroke="#ef4444" stroke-width="0.6" stroke-linecap="round" />
                  <line :x1="(props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)) + 1.4" :y1="(row - 1) * 4.2 + 2.1 - 1.4" :x2="(props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)) - 1.4" :y2="(row - 1) * 4.2 + 2.1 + 1.4" stroke="#ef4444" stroke-width="0.6" stroke-linecap="round" />
                </g>
                <!-- Erased Overlay -->
                <g v-if="isFilled((col - 1) * 45 + row, optNum) && props.aiResults[(col - 1) * 45 + row].aiStatus === 'ERASED'">
                  <circle :cx="props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)" :cy="(row - 1) * 4.2 + 2.1" r="1.4" fill="rgba(255, 255, 255, 0.75)" />
                  <line :x1="(props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)) - 1.1" :y1="(row - 1) * 4.2 + 2.1 - 1.1" :x2="(props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)) + 1.1" :y2="(row - 1) * 4.2 + 2.1 + 1.1" stroke="#9ca3af" stroke-width="0.4" stroke-linecap="round" />
                </g>
                
                <!-- Final Result Checkmark -->
                <path v-if="props.aiResults[(col - 1) * 45 + row].intendedChoice === optNum && props.aiResults[(col - 1) * 45 + row].aiStatus !== 'ERASED'" 
                      d="M -1.0 0 L -0.3 1.0 L 1.5 -1.5" 
                      :transform="`translate(${(props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)) - 3.2}, ${(row - 1) * 4.2 + 2.1})`" 
                      fill="none" stroke="#22c55e" stroke-width="0.6" stroke-linecap="round" stroke-linejoin="round" />
                      
                <!-- Final Result Wrong X -->
                <path v-if="props.aiResults[(col - 1) * 45 + row].intendedChoice !== optNum && isFilled((col - 1) * 45 + row, optNum) && props.aiResults[(col - 1) * 45 + row].aiStatus !== 'ERASED'" 
                      d="M -1.0 -1.0 L 1.0 1.0 M 1.0 -1.0 L -1.0 1.0" 
                      :transform="`translate(${(props.layoutDirection === 'ltr' ? 14.5 + optIdx * 9 : (props.bubbleType === 'numbers' ? 31.5 - optIdx * 9 : 4.5 + optIdx * 9)) - 3.2}, ${(row - 1) * 4.2 + 2.1})`" 
                      fill="none" stroke="#ef4444" stroke-width="0.6" stroke-linecap="round" />
              </g>
            </g>
          </g>
        </g>
      </g>
    </g>

    <!-- FOOTER SIGNATURE BOXES -->
    <g class="footer-section">
      <rect x="8" y="284" width="82" height="11" fill="none" stroke="#e6007e" stroke-width="0.35" />
      <text x="88" y="286.5" font-family="'Cairo', sans-serif" font-weight="bold" font-size="2" fill="#e6007e" text-anchor="end">&#x202B;توقيع الطالب&#x202C;</text>
      <text x="10" y="286.5" font-family="Arial, sans-serif" font-weight="bold" font-size="1.8" fill="#e6007e" text-anchor="start">(Student's Sign)</text>

      <rect x="98" y="284" width="104" height="11" fill="none" stroke="#e6007e" stroke-width="0.35" />
      <text x="200" y="286.5" font-family="'Cairo', sans-serif" font-weight="bold" font-size="2" fill="#e6007e" text-anchor="end">&#x202B;اسم وتوقيع الملاحظ&#x202C;</text>
      <text x="100" y="286.5" font-family="Arial, sans-serif" font-weight="bold" font-size="1.8" fill="#e6007e" text-anchor="start">(Invigilator's Sign)</text>
    </g>
  </svg>
</template>

<script lang="ts">
export default { name: 'OmrSheetMultigraphics' };
</script>

<style scoped>
/* 
  FORCE LTR on all text elements and disable Bidi reordering 
  This ensures that when exported to Canvas (missing fonts/fallback fonts) 
  or Printed, the text elements expand predictably leftwards from the right edges, 
  and never cross boundaries. 
*/
.omr-sheet-yemen * {
  direction: ltr !important;
  unicode-bidi: normal !important;
}
.omr-sheet-yemen {
  display: block;
  background: #ffffff;
  margin: 0 auto;
  font-family: 'Cairo', system-ui, -apple-system, sans-serif;
}
</style>
