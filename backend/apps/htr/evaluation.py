"""
Benchmark Evaluation Framework — measures OCR/HTR accuracy with standard metrics.

Implements the evaluation metrics recommended by KITAB-Bench (ACL 2025)
for Arabic document understanding:

Metrics:
  - CER (Character Error Rate): Levenshtein distance at character level
  - WER (Word Error Rate): Levenshtein distance at word level
  - Accuracy: Exact match percentage
  - Confidence Calibration: How well confidence scores predict accuracy

Usage:
    from apps.htr.evaluation import HTREvaluator

    evaluator = HTREvaluator()

    # Add predictions
    evaluator.add_result(
        question_id=1,
        ground_truth="النص الصحيح",
        predicted_text="النص الصحيح",
        confidence=0.95,
    )

    # Get metrics
    report = evaluator.compute_metrics()
    print(report)

This module is model-agnostic — it evaluates ANY HTR provider's output
against ground truth, enabling fair Model Bake-Off comparisons.
"""

import json
import logging
import os
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger("apps.htr.evaluation")


# ---------------------------------------------------------------------------
# Character Error Rate (CER)
# ---------------------------------------------------------------------------

def levenshtein_distance(source: str, target: str) -> int:
    """
    Compute the Levenshtein (edit) distance between two strings.

    This is the minimum number of single-character edits (insertions,
    deletions, or substitutions) needed to transform source into target.

    Uses the standard dynamic programming approach (O(m*n) time and space).
    """
    if not source:
        return len(target)
    if not target:
        return len(source)

    m, n = len(source), len(target)

    # Use only two rows to save memory (O(n) space)
    prev_row = list(range(n + 1))
    curr_row = [0] * (n + 1)

    for i in range(1, m + 1):
        curr_row[0] = i
        for j in range(1, n + 1):
            cost = 0 if source[i - 1] == target[j - 1] else 1
            curr_row[j] = min(
                prev_row[j] + 1,       # Deletion
                curr_row[j - 1] + 1,    # Insertion
                prev_row[j - 1] + cost, # Substitution
            )
        prev_row, curr_row = curr_row, prev_row

    return prev_row[n]


def character_error_rate(ground_truth: str, predicted: str) -> float:
    """
    Compute Character Error Rate (CER).

    CER = levenshtein_distance(gt, pred) / len(gt)

    Returns:
        float: CER as a value between 0.0 (perfect) and potentially > 1.0
               (when predicted text is much longer/different than ground truth)
    """
    if not ground_truth:
        return 0.0 if not predicted else 1.0

    distance = levenshtein_distance(ground_truth, predicted)
    return distance / len(ground_truth)


def word_error_rate(ground_truth: str, predicted: str) -> float:
    """
    Compute Word Error Rate (WER).

    WER = levenshtein_distance(gt_words, pred_words) / len(gt_words)

    Words are split by whitespace. This measures accuracy at the word level,
    which is often more meaningful for handwriting evaluation than CER.
    """
    gt_words = ground_truth.split()
    pred_words = predicted.split()

    if not gt_words:
        return 0.0 if not pred_words else 1.0

    # Convert word lists to strings for edit distance
    # (treat each word as a single "character" in the sequence)
    distance = _word_levenshtein(gt_words, pred_words)
    return distance / len(gt_words)


def _word_levenshtein(source: list, target: list) -> int:
    """Levenshtein distance operating on word lists instead of characters."""
    m, n = len(source), len(target)
    prev_row = list(range(n + 1))
    curr_row = [0] * (n + 1)

    for i in range(1, m + 1):
        curr_row[0] = i
        for j in range(1, n + 1):
            cost = 0 if source[i - 1] == target[j - 1] else 1
            curr_row[j] = min(
                prev_row[j] + 1,
                curr_row[j - 1] + 1,
                prev_row[j - 1] + cost,
            )
        prev_row, curr_row = curr_row, prev_row

    return prev_row[n]


def normalize_arabic_text(text: str) -> str:
    """
    Normalize Arabic text for fair comparison.

    Applies standard Arabic text normalization:
    - Remove diacritics (tashkeel: fatha, damma, kasra, etc.)
    - Normalize alef variants (آ أ إ → ا)
    - Normalize taa marbuta (ة → ه) — optional, configurable
    - Normalize whitespace
    - Strip leading/trailing whitespace
    """
    if not text:
        return ""

    # Remove Arabic diacritics (tashkeel)
    diacritics = [
        '\u064B',  # fathatan
        '\u064C',  # dammatan
        '\u064D',  # kasratan
        '\u064E',  # fatha
        '\u064F',  # damma
        '\u0650',  # kasra
        '\u0651',  # shadda
        '\u0652',  # sukun
        '\u0670',  # superscript alef
    ]
    for d in diacritics:
        text = text.replace(d, '')

    # Normalize alef variants
    alef_variants = {
        '\u0622': '\u0627',  # آ → ا (alef madda)
        '\u0623': '\u0627',  # أ → ا (alef hamza above)
        '\u0625': '\u0627',  # إ → ا (alef hamza below)
        '\u0671': '\u0627',  # ٱ → ا (alef wasla)
    }
    for variant, normalized in alef_variants.items():
        text = text.replace(variant, normalized)

    # Normalize whitespace
    text = ' '.join(text.split())

    return text.strip()


# ---------------------------------------------------------------------------
# Evaluation Result
# ---------------------------------------------------------------------------

@dataclass
class QuestionEvaluation:
    """Evaluation result for a single question."""
    question_id: int
    ground_truth: str
    predicted_text: str
    confidence: float
    cer: float
    wer: float
    is_exact_match: bool
    is_empty_gt: bool
    is_empty_pred: bool
    processing_time_ms: float = 0.0
    provider_used: str = ""


@dataclass
class EvaluationReport:
    """Aggregated evaluation report for a benchmark run."""
    provider_name: str
    model_name: str
    total_questions: int
    questions_evaluated: int
    questions_empty: int

    # Aggregate Metrics
    mean_cer: float
    median_cer: float
    mean_wer: float
    median_wer: float
    exact_match_accuracy: float

    # Confidence Calibration
    mean_confidence: float
    confidence_cer_correlation: float

    # Timing
    total_time_ms: float
    mean_time_per_question_ms: float

    # Per-question details
    question_results: List[QuestionEvaluation] = field(default_factory=list)

    # Metadata
    timestamp: str = ""
    notes: str = ""

    def to_dict(self) -> dict:
        """Serialize report for JSON storage."""
        return {
            "provider_name": self.provider_name,
            "model_name": self.model_name,
            "total_questions": self.total_questions,
            "questions_evaluated": self.questions_evaluated,
            "questions_empty": self.questions_empty,
            "metrics": {
                "mean_cer": self.mean_cer,
                "median_cer": self.median_cer,
                "mean_wer": self.mean_wer,
                "median_wer": self.median_wer,
                "exact_match_accuracy": self.exact_match_accuracy,
            },
            "confidence": {
                "mean_confidence": self.mean_confidence,
                "confidence_cer_correlation": self.confidence_cer_correlation,
            },
            "timing": {
                "total_time_ms": self.total_time_ms,
                "mean_time_per_question_ms": self.mean_time_per_question_ms,
            },
            "timestamp": self.timestamp,
            "notes": self.notes,
        }

    def summary(self) -> str:
        """Human-readable summary of the evaluation."""
        return (
            f"=== Evaluation Report: {self.provider_name} ({self.model_name}) ===\n"
            f"  Questions: {self.questions_evaluated}/{self.total_questions} "
            f"({self.questions_empty} empty)\n"
            f"  Mean CER:  {self.mean_cer:.4f} ({self.mean_cer*100:.2f}%)\n"
            f"  Mean WER:  {self.mean_wer:.4f} ({self.mean_wer*100:.2f}%)\n"
            f"  Exact Match Accuracy: {self.exact_match_accuracy:.4f} "
            f"({self.exact_match_accuracy*100:.2f}%)\n"
            f"  Mean Confidence: {self.mean_confidence:.4f}\n"
            f"  Avg Time/Question: {self.mean_time_per_question_ms:.1f}ms\n"
        )


# ---------------------------------------------------------------------------
# HTR Evaluator
# ---------------------------------------------------------------------------

class HTREvaluator:
    """
    Evaluator for comparing HTR provider outputs against ground truth.

    Supports:
    - Arabic text normalization (diacritics, alef variants)
    - CER and WER computation
    - Confidence calibration analysis
    - Multi-provider comparison (Model Bake-Off)

    Usage:
        evaluator = HTREvaluator(normalize_arabic=True)

        for sample in test_set:
            evaluator.add_result(
                question_id=sample["id"],
                ground_truth=sample["text"],
                predicted_text=model_output,
                confidence=model_confidence,
                provider_used="qwen_vl",
            )

        report = evaluator.compute_metrics(
            provider_name="qwen_vl",
            model_name="Qwen2.5-VL-3B",
        )
        print(report.summary())
    """

    def __init__(self, normalize_arabic: bool = True):
        self._results: List[QuestionEvaluation] = []
        self._normalize_arabic = normalize_arabic

    def add_result(
        self,
        question_id: int,
        ground_truth: str,
        predicted_text: str,
        confidence: float = 0.0,
        processing_time_ms: float = 0.0,
        provider_used: str = "",
    ):
        """Add a single prediction result for evaluation."""
        # Normalize if configured
        gt_normalized = (
            normalize_arabic_text(ground_truth)
            if self._normalize_arabic else ground_truth.strip()
        )
        pred_normalized = (
            normalize_arabic_text(predicted_text)
            if self._normalize_arabic else predicted_text.strip()
        )

        # Skip empty ground truth (nothing to evaluate)
        is_empty_gt = not bool(gt_normalized)
        is_empty_pred = not bool(pred_normalized)

        if is_empty_gt and is_empty_pred:
            cer = 0.0
            wer = 0.0
            is_exact = True
        elif is_empty_gt:
            cer = 1.0
            wer = 1.0
            is_exact = False
        else:
            cer = character_error_rate(gt_normalized, pred_normalized)
            wer = word_error_rate(gt_normalized, pred_normalized)
            is_exact = (gt_normalized == pred_normalized)

        self._results.append(QuestionEvaluation(
            question_id=question_id,
            ground_truth=ground_truth,
            predicted_text=predicted_text,
            confidence=confidence,
            cer=round(cer, 6),
            wer=round(wer, 6),
            is_exact_match=is_exact,
            is_empty_gt=is_empty_gt,
            is_empty_pred=is_empty_pred,
            processing_time_ms=processing_time_ms,
            provider_used=provider_used,
        ))

    def compute_metrics(
        self,
        provider_name: str = "",
        model_name: str = "",
        notes: str = "",
    ) -> EvaluationReport:
        """
        Compute aggregate metrics from all added results.

        Returns:
            EvaluationReport with mean/median CER, WER, accuracy, etc.
        """
        if not self._results:
            return EvaluationReport(
                provider_name=provider_name,
                model_name=model_name,
                total_questions=0,
                questions_evaluated=0,
                questions_empty=0,
                mean_cer=0.0, median_cer=0.0,
                mean_wer=0.0, median_wer=0.0,
                exact_match_accuracy=0.0,
                mean_confidence=0.0,
                confidence_cer_correlation=0.0,
                total_time_ms=0.0,
                mean_time_per_question_ms=0.0,
            )

        # Filter to non-empty ground truth for metric computation
        evaluated = [r for r in self._results if not r.is_empty_gt]
        empty = [r for r in self._results if r.is_empty_gt]

        if not evaluated:
            return EvaluationReport(
                provider_name=provider_name,
                model_name=model_name,
                total_questions=len(self._results),
                questions_evaluated=0,
                questions_empty=len(empty),
                mean_cer=0.0, median_cer=0.0,
                mean_wer=0.0, median_wer=0.0,
                exact_match_accuracy=0.0,
                mean_confidence=0.0,
                confidence_cer_correlation=0.0,
                total_time_ms=0.0,
                mean_time_per_question_ms=0.0,
                question_results=self._results,
            )

        # CER statistics
        cers = [r.cer for r in evaluated]
        mean_cer = sum(cers) / len(cers)
        median_cer = sorted(cers)[len(cers) // 2]

        # WER statistics
        wers = [r.wer for r in evaluated]
        mean_wer = sum(wers) / len(wers)
        median_wer = sorted(wers)[len(wers) // 2]

        # Exact match accuracy
        exact_matches = sum(1 for r in evaluated if r.is_exact_match)
        exact_match_accuracy = exact_matches / len(evaluated)

        # Confidence analysis
        confidences = [r.confidence for r in evaluated]
        mean_confidence = sum(confidences) / len(confidences)

        # Confidence-CER correlation (Pearson)
        conf_cer_corr = self._pearson_correlation(
            confidences, [1.0 - cer for cer in cers]
        )

        # Timing
        total_time = sum(r.processing_time_ms for r in self._results)
        mean_time = total_time / len(self._results) if self._results else 0.0

        from datetime import datetime
        return EvaluationReport(
            provider_name=provider_name,
            model_name=model_name,
            total_questions=len(self._results),
            questions_evaluated=len(evaluated),
            questions_empty=len(empty),
            mean_cer=round(mean_cer, 6),
            median_cer=round(median_cer, 6),
            mean_wer=round(mean_wer, 6),
            median_wer=round(median_wer, 6),
            exact_match_accuracy=round(exact_match_accuracy, 6),
            mean_confidence=round(mean_confidence, 6),
            confidence_cer_correlation=round(conf_cer_corr, 6),
            total_time_ms=round(total_time, 2),
            mean_time_per_question_ms=round(mean_time, 2),
            question_results=self._results,
            timestamp=datetime.utcnow().isoformat(),
            notes=notes,
        )

    def reset(self):
        """Clear all stored results for a fresh evaluation run."""
        self._results.clear()

    def save_report(self, report: EvaluationReport, filepath: str):
        """Save evaluation report to JSON file."""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(report.to_dict(), f, ensure_ascii=False, indent=2)
        logger.info("Evaluation report saved to: %s", filepath)

    @staticmethod
    def _pearson_correlation(x: list, y: list) -> float:
        """Compute Pearson correlation coefficient between two lists."""
        n = len(x)
        if n < 2:
            return 0.0

        mean_x = sum(x) / n
        mean_y = sum(y) / n

        numerator = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y))
        denominator_x = sum((xi - mean_x) ** 2 for xi in x) ** 0.5
        denominator_y = sum((yi - mean_y) ** 2 for yi in y) ** 0.5

        denominator = denominator_x * denominator_y
        if denominator == 0:
            return 0.0

        return numerator / denominator


# ---------------------------------------------------------------------------
# Model Bake-Off Runner
# ---------------------------------------------------------------------------

class ModelBakeOff:
    """
    Runs the same test set against multiple HTR providers and compares results.

    Usage:
        from core.providers import get_engine

        bakeoff = ModelBakeOff(test_data=my_test_samples)
        bakeoff.add_provider("trocr", get_engine("htr", "trocr"))
        bakeoff.add_provider("qwen_vl", get_engine("htr", "qwen_vl"))

        comparison = bakeoff.run()
        bakeoff.print_comparison(comparison)
    """

    def __init__(self, test_data: List[dict] = None):
        """
        Args:
            test_data: List of dicts with:
                - question_id: int
                - image_path: str (path to cropped region image)
                - ground_truth: str (expected text)
                - region: dict (coordinates, optional)
        """
        self._test_data = test_data or []
        self._providers: Dict[str, object] = {}

    def add_provider(self, name: str, engine):
        """Register a provider for comparison."""
        self._providers[name] = engine

    def load_test_data(self, filepath: str):
        """Load test data from a JSON file."""
        with open(filepath, "r", encoding="utf-8") as f:
            self._test_data = json.load(f)
        logger.info("Loaded %d test samples from: %s", len(self._test_data), filepath)

    def run(self, normalize_arabic: bool = True) -> Dict[str, EvaluationReport]:
        """
        Run all providers against the test set and return comparison.

        Returns:
            Dict mapping provider_name → EvaluationReport
        """
        results = {}

        for provider_name, engine in self._providers.items():
            logger.info("=== Running Bake-Off for: %s ===", provider_name)
            evaluator = HTREvaluator(normalize_arabic=normalize_arabic)

            for sample in self._test_data:
                q_id = sample["question_id"]
                gt = sample["ground_truth"]
                image_path = sample["image_path"]

                # Run inference
                start = time.perf_counter()
                try:
                    input_data = {"image_path": image_path}
                    context = {
                        "template": {
                            "essay_regions": [{
                                "question_id": q_id,
                                "region": sample.get("region", {
                                    "x": 0, "y": 0,
                                    "width": 0, "height": 0,
                                }),
                            }],
                        },
                    }
                    result = engine.process(input_data, context)
                    elapsed = (time.perf_counter() - start) * 1000

                    # Extract predicted text
                    questions = result.data.get("questions", [])
                    predicted = questions[0]["extracted_text"] if questions else ""
                    confidence = questions[0].get("overall_confidence", 0.0) if questions else 0.0

                except Exception as e:
                    elapsed = (time.perf_counter() - start) * 1000
                    predicted = ""
                    confidence = 0.0
                    logger.error(
                        "Provider '%s' failed on Q%d: %s",
                        provider_name, q_id, str(e)
                    )

                evaluator.add_result(
                    question_id=q_id,
                    ground_truth=gt,
                    predicted_text=predicted,
                    confidence=confidence,
                    processing_time_ms=elapsed,
                    provider_used=provider_name,
                )

            report = evaluator.compute_metrics(
                provider_name=provider_name,
                model_name=getattr(engine, '_model_name', 'unknown'),
            )
            results[provider_name] = report
            logger.info(report.summary())

        return results

    @staticmethod
    def print_comparison(results: Dict[str, EvaluationReport]):
        """Print a formatted comparison table of all providers."""
        if not results:
            print("No results to compare.")
            return

        header = f"{'Provider':<20} {'CER':>8} {'WER':>8} {'Accuracy':>10} {'Confidence':>12} {'Time/Q':>10}"
        separator = "-" * len(header)

        print(f"\n{separator}")
        print("MODEL BAKE-OFF RESULTS")
        print(separator)
        print(header)
        print(separator)

        for name, report in sorted(results.items(), key=lambda x: x[1].mean_cer):
            print(
                f"{name:<20} "
                f"{report.mean_cer:>7.4f} "
                f"{report.mean_wer:>7.4f} "
                f"{report.exact_match_accuracy:>9.4f} "
                f"{report.mean_confidence:>11.4f} "
                f"{report.mean_time_per_question_ms:>8.1f}ms"
            )

        print(separator)
        print(f"Winner (lowest CER): {min(results.items(), key=lambda x: x[1].mean_cer)[0]}")
        print()
