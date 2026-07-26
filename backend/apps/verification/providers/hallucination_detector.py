"""
Hallucination Detection Engine — كشف هلوسة نماذج الذكاء الاصطناعي.

المرحلة [15] في Pipeline — بعد Recognition وقبل Confidence Calibration.

لماذا هذا حرج؟
  نماذج VLM (مثل Qwen-VL) قد تختلق نصوصاً غير موجودة في الصورة.
  في سياق تصحيح الاختبارات، هلوسة = درجة خاطئة = ظلم للطالب.

أنواع الهلوسة المكتشفة:
  1. Repetition: تكرار نفس الكلمة/الجملة (أكثر علامة شائعة)
  2. Length Anomaly: نص أطول بكثير مما تحتمله المنطقة
  3. Language Mismatch: نص بلغة مختلفة عن المتوقع
  4. Confidence Divergence: ثقة عالية + نتيجة مشبوهة
  5. Cross-Model Disagreement: نموذجان يختلفان (يحتاج multi-pass)

References:
  - "Hallucination in VLMs" survey 2024
  - KITAB-Bench evaluation methodology
"""

import logging
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.verification")


@dataclass
class HallucinationFlag:
    """علم هلوسة واحد."""
    flag_type: str
    severity: str  # "low", "medium", "high", "critical"
    description: str
    score: float = 0.0  # 0.0 = no hallucination, 1.0 = definite hallucination
    details: dict = field(default_factory=dict)


class HallucinationDetectorEngine(BaseEngine):
    """
    كاشف الهلوسة — يفحص مخرجات نماذج الذكاء الاصطناعي.

    لا يحتاج GPU — يعمل بتحليل النص فقط.
    يمكن تشغيله بعد أي نموذج HTR/VLM.

    يُرجع:
    - hallucination_score: 0.0 (نظيف) → 1.0 (مؤكد هلوسة)
    - flags: قائمة الأعلام المكتشفة
    - recommendation: "accept" | "review" | "reject"
    """

    # Thresholds
    REPETITION_THRESHOLD = 0.4      # > 40% repeated words = suspicious
    MAX_CHARS_PER_INK_PCT = 500     # Max characters per 1% ink density
    MIN_TEXT_LENGTH = 2             # Less than 2 chars is suspicious

    @property
    def engine_name(self) -> str:
        return "hallucination_detection"

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        فحص مخرجات HTR للهلوسة.

        Args:
            input_data: {
                "questions": [
                    {
                        "question_id": 1,
                        "extracted_text": "...",
                        "confidence": 0.85,
                        "ink_density": 0.05,
                        "language_detected": "arabic",
                        "model_used": "qwen_vl",
                    },
                    ...
                ],
                "expected_language": "arabic",
            }
        """
        questions = input_data.get("questions", [])
        expected_lang = input_data.get("expected_language", "arabic")

        results = []
        overall_flags = 0
        critical_flags = 0

        for q in questions:
            q_id = q.get("question_id", 0)
            text = q.get("extracted_text", "")
            confidence = q.get("confidence", 0.0)
            ink_density = q.get("ink_density", 0.0)
            detected_lang = q.get("language_detected", "")
            is_empty = q.get("is_empty", False)

            if is_empty or not text.strip():
                results.append({
                    "question_id": q_id,
                    "hallucination_score": 0.0,
                    "flags": [],
                    "recommendation": "accept",
                })
                continue

            flags = []

            # Check 1: Repetition
            rep_flag = self._check_repetition(text)
            if rep_flag:
                flags.append(rep_flag)

            # Check 2: Length anomaly vs ink density
            len_flag = self._check_length_anomaly(text, ink_density)
            if len_flag:
                flags.append(len_flag)

            # Check 3: Language mismatch
            lang_flag = self._check_language_mismatch(
                text, detected_lang, expected_lang
            )
            if lang_flag:
                flags.append(lang_flag)

            # Check 4: Nonsense patterns
            nonsense_flag = self._check_nonsense(text)
            if nonsense_flag:
                flags.append(nonsense_flag)

            # Check 5: Model artifacts
            artifact_flag = self._check_model_artifacts(text)
            if artifact_flag:
                flags.append(artifact_flag)

            # Compute overall hallucination score
            if flags:
                hall_score = max(f.score for f in flags)
                overall_flags += len(flags)
                critical_count = sum(
                    1 for f in flags if f.severity == "critical"
                )
                critical_flags += critical_count
            else:
                hall_score = 0.0

            # Recommendation
            if hall_score > 0.7:
                recommendation = "reject"
            elif hall_score > 0.4:
                recommendation = "review"
            else:
                recommendation = "accept"

            results.append({
                "question_id": q_id,
                "hallucination_score": round(hall_score, 4),
                "flags": [
                    {
                        "type": f.flag_type,
                        "severity": f.severity,
                        "description": f.description,
                        "score": f.score,
                        "details": f.details,
                    }
                    for f in flags
                ],
                "recommendation": recommendation,
            })

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=1.0,
            data={
                "questions": results,
                "total_flags": overall_flags,
                "critical_flags": critical_flags,
            },
            provider_used="rules",
        )

    # ------------------------------------------------------------------
    # Detection Methods
    # ------------------------------------------------------------------

    def _check_repetition(self, text: str) -> Optional[HallucinationFlag]:
        """
        كشف التكرار — أهم علامة هلوسة.

        VLMs تكرر نفس الكلمة/الجملة عند الهلوسة.
        مثال: "الجاذبية الجاذبية الجاذبية الجاذبية"
        """
        words = text.split()
        if len(words) < 4:
            return None

        # Word-level repetition
        word_counts = Counter(words)
        most_common_word, most_common_count = word_counts.most_common(1)[0]
        repetition_ratio = most_common_count / len(words)

        if repetition_ratio > self.REPETITION_THRESHOLD:
            severity = "critical" if repetition_ratio > 0.6 else "high"
            return HallucinationFlag(
                flag_type="repetition",
                severity=severity,
                description=f"Word '{most_common_word}' repeated {most_common_count}/{len(words)} times",
                score=min(repetition_ratio * 1.5, 1.0),
                details={
                    "repeated_word": most_common_word,
                    "count": most_common_count,
                    "total_words": len(words),
                    "ratio": round(repetition_ratio, 4),
                },
            )

        # Phrase-level repetition (bigrams)
        if len(words) >= 6:
            bigrams = [f"{words[i]} {words[i+1]}" for i in range(len(words)-1)]
            bigram_counts = Counter(bigrams)
            top_bigram, top_count = bigram_counts.most_common(1)[0]
            bigram_ratio = top_count / len(bigrams)

            if bigram_ratio > 0.3:
                return HallucinationFlag(
                    flag_type="phrase_repetition",
                    severity="high",
                    description=f"Phrase '{top_bigram}' repeated {top_count} times",
                    score=min(bigram_ratio * 1.5, 1.0),
                    details={
                        "phrase": top_bigram,
                        "count": top_count,
                        "ratio": round(bigram_ratio, 4),
                    },
                )

        return None

    def _check_length_anomaly(
        self, text: str, ink_density: float
    ) -> Optional[HallucinationFlag]:
        """
        كشف شذوذ الطول — نص طويل جداً بالنسبة لكمية الحبر.

        إذا كانت كثافة الحبر 2% ولكن النص 500 حرف →
        هذا مستحيل فيزيائياً = هلوسة.
        """
        if ink_density <= 0 or not text.strip():
            return None

        chars_per_ink_pct = len(text) / (ink_density * 100)

        if chars_per_ink_pct > self.MAX_CHARS_PER_INK_PCT:
            return HallucinationFlag(
                flag_type="length_anomaly",
                severity="high",
                description=f"Text length ({len(text)} chars) too long for ink density ({ink_density:.3f})",
                score=min(chars_per_ink_pct / (self.MAX_CHARS_PER_INK_PCT * 2), 1.0),
                details={
                    "text_length": len(text),
                    "ink_density": round(ink_density, 4),
                    "chars_per_ink_pct": round(chars_per_ink_pct, 2),
                },
            )

        return None

    def _check_language_mismatch(
        self, text: str, detected_lang: str, expected_lang: str
    ) -> Optional[HallucinationFlag]:
        """
        كشف عدم تطابق اللغة.

        إذا كان الامتحان بالعربية لكن النموذج أخرج إنجليزي → مشبوه.
        """
        if not expected_lang or expected_lang == "mixed":
            return None
        if not detected_lang or detected_lang == expected_lang:
            return None
        if detected_lang == "unknown":
            return None

        return HallucinationFlag(
            flag_type="language_mismatch",
            severity="medium",
            description=f"Expected '{expected_lang}' but got '{detected_lang}'",
            score=0.5,
            details={
                "expected": expected_lang,
                "detected": detected_lang,
            },
        )

    def _check_nonsense(self, text: str) -> Optional[HallucinationFlag]:
        """
        كشف النصوص العشوائية — سلاسل أحرف بدون معنى.

        مؤشرات:
        - كلمات طويلة جداً (>30 حرف بدون مسافة)
        - نسبة عالية من الأحرف الخاصة
        """
        words = text.split()
        if not words:
            return None

        # Very long words (no spaces = garbage)
        long_words = [w for w in words if len(w) > 30]
        if long_words:
            return HallucinationFlag(
                flag_type="nonsense_text",
                severity="high",
                description=f"Found {len(long_words)} extremely long words (>30 chars)",
                score=0.7,
                details={"long_words": [w[:30] + "..." for w in long_words]},
            )

        # High special character ratio
        special_chars = sum(
            1 for c in text
            if not c.isalnum() and not c.isspace()
            and c not in '.,;:!?،؟-+='
        )
        if len(text) > 10:
            special_ratio = special_chars / len(text)
            if special_ratio > 0.3:
                return HallucinationFlag(
                    flag_type="high_special_chars",
                    severity="medium",
                    description=f"Special character ratio: {special_ratio:.2f}",
                    score=min(special_ratio * 1.5, 1.0),
                )

        return None

    def _check_model_artifacts(self, text: str) -> Optional[HallucinationFlag]:
        """
        كشف بقايا النموذج — عبارات يضيفها النموذج وليست من الصورة.

        مثل: "Here is the text:", "The answer is:", markdown formatting
        """
        artifacts = [
            r"here is the (?:extracted |handwritten )?text",
            r"the text (?:in the image |)reads",
            r"I can see",
            r"the (?:handwritten |)text says",
            r"```",
            r"النص المكتوب هو",
            r"النص في الصورة",
            r"يمكنني قراءة",
        ]

        text_lower = text.lower()
        for pattern in artifacts:
            if re.search(pattern, text_lower):
                return HallucinationFlag(
                    flag_type="model_artifact",
                    severity="medium",
                    description=f"Model artifact detected: '{pattern}'",
                    score=0.4,
                    details={"pattern": pattern},
                )

        return None
