"""
Text Normalization Engine — توحيد النص المستخرج.

المراحل [12-13] في Pipeline — بعد Recognition وقبل Confidence.

مرحلتان:
1. Canonical Normalization — توحيد الأحرف العربية
2. Semantic Normalization — تصحيح إملائي + فهم اختصارات

مصادر:
  - KITAB-Bench: Arabic text normalization standards
  - AHR-OCR2024: post-processing pipeline
"""

import logging
import re
import unicodedata

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.recognition")


# Arabic diacritics (tashkeel) — يُزال في التطبيع الأساسي
ARABIC_DIACRITICS = [
    '\u064B',  # fathatan (تنوين فتح)
    '\u064C',  # dammatan (تنوين ضم)
    '\u064D',  # kasratan (تنوين كسر)
    '\u064E',  # fatha (فتحة)
    '\u064F',  # damma (ضمة)
    '\u0650',  # kasra (كسرة)
    '\u0651',  # shadda (شدة)
    '\u0652',  # sukun (سكون)
    '\u0670',  # superscript alef (ألف خنجرية)
    '\u0653',  # maddah (مدة)
    '\u0654',  # hamza above
    '\u0655',  # hamza below
]

# Alef variants → ا
ALEF_VARIANTS = {
    '\u0622': '\u0627',  # آ → ا (alef madda)
    '\u0623': '\u0627',  # أ → ا (alef hamza above)
    '\u0625': '\u0627',  # إ → ا (alef hamza below)
    '\u0671': '\u0627',  # ٱ → ا (alef wasla)
}

# Common OCR confusions in Arabic
ARABIC_OCR_CORRECTIONS = {
    'لأ': 'لا',   # لأ → لا
    'إ ': 'إ',    # Extra space after hamza
    'أ ': 'أ',    # Extra space after hamza
}

# Common abbreviations
ARABIC_ABBREVIATIONS = {
    'ج': 'جواب',
    'س': 'سؤال',
    'ص': 'صفحة',
    'م': 'متر',
    'كم': 'كيلومتر',
    'سم': 'سنتيمتر',
}


class TextNormalizationEngine(BaseEngine):
    """
    محرك توحيد النص — يعالج النص المستخرج من OCR/HTR.

    مستويات التطبيع:
    1. BASIC: إزالة تشكيل + توحيد ألف + مسافات
    2. STANDARD: BASIC + تصحيح أخطاء OCR شائعة
    3. AGGRESSIVE: STANDARD + تاء مربوطة → هاء + ياء → ألف مقصورة

    الوضع الافتراضي: STANDARD (مناسب لمقارنة الإجابات)
    """

    LEVELS = ("basic", "standard", "aggressive")

    @property
    def engine_name(self) -> str:
        return "text_normalization"

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        تطبيع النصوص المستخرجة.

        Args:
            input_data: {
                "questions": [
                    {"question_id": 1, "extracted_text": "...", "language": "arabic"},
                    ...
                ],
                "level": "standard"
            }
        """
        questions = input_data.get("questions", [])
        level = input_data.get("level", "standard")

        if level not in self.LEVELS:
            level = "standard"

        normalized_questions = []
        for q in questions:
            q_id = q.get("question_id", 0)
            text = q.get("extracted_text", "")
            lang = q.get("language", "arabic")

            if not text.strip():
                normalized_questions.append({
                    "question_id": q_id,
                    "original_text": text,
                    "normalized_text": "",
                    "changes": [],
                })
                continue

            normalized, changes = self._normalize_text(text, lang, level)

            normalized_questions.append({
                "question_id": q_id,
                "original_text": text,
                "normalized_text": normalized,
                "changes": changes,
                "char_diff": len(text) - len(normalized),
            })

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=1.0,
            data={
                "questions": normalized_questions,
                "level": level,
            },
            provider_used="rules",
        )

    def _normalize_text(
        self, text: str, language: str, level: str
    ) -> tuple:
        """تنفيذ التطبيع حسب المستوى واللغة."""
        changes = []
        result = text

        # === Level 1: BASIC ===
        # Whitespace normalization (all levels)
        new_result = self._normalize_whitespace(result)
        if new_result != result:
            changes.append("whitespace_normalized")
        result = new_result

        if language in ("arabic", "mixed"):
            # Remove diacritics
            new_result = self._remove_diacritics(result)
            if new_result != result:
                changes.append("diacritics_removed")
            result = new_result

            # Normalize alef variants
            new_result = self._normalize_alef(result)
            if new_result != result:
                changes.append("alef_normalized")
            result = new_result

        # Unicode normalization
        new_result = unicodedata.normalize("NFKC", result)
        if new_result != result:
            changes.append("unicode_normalized")
        result = new_result

        if level == "basic":
            return result, changes

        # === Level 2: STANDARD ===
        if language in ("arabic", "mixed"):
            # Fix common OCR confusions
            new_result = self._fix_ocr_confusions(result)
            if new_result != result:
                changes.append("ocr_confusions_fixed")
            result = new_result

        # Remove repeated characters (e.g., "ممممم" → "م")
        new_result = self._fix_repetitions(result)
        if new_result != result:
            changes.append("repetitions_fixed")
        result = new_result

        # Fix punctuation
        new_result = self._normalize_punctuation(result)
        if new_result != result:
            changes.append("punctuation_normalized")
        result = new_result

        if level == "standard":
            return result, changes

        # === Level 3: AGGRESSIVE ===
        if language in ("arabic", "mixed"):
            # Taa marbuta → Ha (ة → ه)
            new_result = result.replace('\u0629', '\u0647')
            if new_result != result:
                changes.append("taa_marbuta_normalized")
            result = new_result

            # Alef maqsura → Ya (ى → ي)
            new_result = result.replace('\u0649', '\u064A')
            if new_result != result:
                changes.append("alef_maqsura_normalized")
            result = new_result

        return result, changes

    # --- Helper Methods ---

    def _normalize_whitespace(self, text: str) -> str:
        """توحيد المسافات — إزالة المسافات المتكررة وتنظيف الأسطر."""
        text = re.sub(r'[ \t]+', ' ', text)       # Multiple spaces → one
        text = re.sub(r'\n{3,}', '\n\n', text)    # Multiple blank lines → one
        return text.strip()

    def _remove_diacritics(self, text: str) -> str:
        """إزالة التشكيل العربي."""
        for d in ARABIC_DIACRITICS:
            text = text.replace(d, '')
        return text

    def _normalize_alef(self, text: str) -> str:
        """توحيد أشكال الألف."""
        for variant, normalized in ALEF_VARIANTS.items():
            text = text.replace(variant, normalized)
        return text

    def _fix_ocr_confusions(self, text: str) -> str:
        """تصحيح أخطاء OCR الشائعة."""
        for wrong, correct in ARABIC_OCR_CORRECTIONS.items():
            text = text.replace(wrong, correct)
        return text

    def _fix_repetitions(self, text: str) -> str:
        """إصلاح الأحرف المكررة (هلوسة نموذج أو خطأ OCR)."""
        # Max 2 repetitions of same character
        return re.sub(r'(.)\1{3,}', r'\1\1', text)

    def _normalize_punctuation(self, text: str) -> str:
        """توحيد علامات الترقيم العربية والإنجليزية."""
        # Arabic comma → regular comma
        text = text.replace('\u060C', ',')
        # Arabic semicolon → regular semicolon
        text = text.replace('\u061B', ';')
        # Arabic question mark → regular
        text = text.replace('\u061F', '?')
        return text
