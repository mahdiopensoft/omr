"""
LLM Judge Provider — تقييم الإجابات المقالية باستخدام نموذج لغوي.

Pipeline (من pl.md):
  Question + Reference Answer + Rubric + Student Answer
       ↓
  Build structured prompt (JSON output expected)
       ↓
  LLM Inference (Qwen / Llama / any OpenAI-compatible)
       ↓
  Parse JSON response → per-criterion scores + reasoning
       ↓
  Confidence = average of criterion scores / max scores

Provider Pattern:
  JudgeEngine
  ├── LocalLLMJudge (vLLM / llama.cpp — local inference)
  ├── APIJudge (OpenAI-compatible API endpoint)
  └── FutureJudge

Prompt Template (Arabic/English bilingual):
  System: You are a strict exam grader. Grade the student's answer based
          on the rubric criteria. Return JSON only.
  User: Question, Reference Answer, Rubric Criteria, Student Answer
  Output: {"scores": {"criterion": score, ...}, "total": X, "reasoning": "..."}
"""

import json
import logging
import time

import requests

from django.conf import settings

from core.base_engine import BaseEngine, EngineResult

logger = logging.getLogger("apps.judge")

# Default grading prompt template
JUDGE_SYSTEM_PROMPT = """You are a strict, fair exam grader for an academic institution.
You must grade the student's answer based ONLY on the provided rubric criteria.

RULES:
1. Grade each criterion independently
2. Award partial marks when the answer partially meets a criterion
3. If the student wrote nothing relevant, award 0
4. Your reasoning must reference specific parts of the student's answer
5. Be consistent — same quality of answer should always get the same score
6. Return ONLY valid JSON — no other text

OUTPUT FORMAT:
{
  "scores": {"criterion_name": awarded_points, ...},
  "total": total_awarded,
  "max": maximum_possible,
  "reasoning": "Brief explanation of why these scores were given"
}"""

JUDGE_USER_PROMPT_TEMPLATE = """
QUESTION:
{question_text}

REFERENCE ANSWER:
{reference_answer}

GRADING RUBRIC:
{rubric_criteria}

STUDENT'S ANSWER:
{student_answer}

Grade the student's answer according to the rubric. Return JSON only.
"""


class LocalLLMJudge(BaseEngine):
    """
    LLM Judge using a local inference endpoint (vLLM, llama.cpp, Ollama, etc.)
    or any OpenAI-compatible API.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._api_url = kwargs.get(
            "api_url",
            getattr(settings, "ENGINE_CONFIG", {}).get(
                "LLM_JUDGE_API_URL", "http://localhost:8080/v1/chat/completions"
            )
        )
        self._model_name = kwargs.get(
            "model_name",
            getattr(settings, "ENGINE_CONFIG", {}).get(
                "LLM_JUDGE_MODEL", "qwen2.5-7b-instruct"
            )
        )
        self._temperature = kwargs.get("temperature", 0.1)
        self._max_tokens = kwargs.get("max_tokens", 1024)

    @property
    def engine_name(self) -> str:
        return "judge"

    def _process(self, input_data: dict, context: dict = None) -> EngineResult:
        """
        Evaluate all essay answers.

        Args:
            input_data: {
                "htr_result": HTR engine output with extracted text,
            }
            context: {
                "template": template with essay_regions,
                "answer_key": {"essay_rubrics": [...]},
                "rubrics": [RubricTemplate data]
            }
        """
        htr_data = input_data.get("htr_result", {})
        htr_questions = htr_data.get("questions", [])
        rubrics = (context or {}).get("rubrics", [])
        answer_key = (context or {}).get("answer_key", {})
        essay_rubrics = answer_key.get("essay_rubrics", rubrics)

        if not htr_questions:
            return EngineResult(
                engine_name=self.engine_name,
                status="skipped",
                confidence=1.0,
                data={"message": "No HTR questions to evaluate"},
                provider_used=self._model_name,
            )

        question_results = []
        total_score = 0
        total_max = 0
        confidences = []

        for htr_q in htr_questions:
            q_id = htr_q.get("question_id")
            student_answer = htr_q.get("extracted_text", "")

            # Find matching rubric
            rubric = self._find_rubric(q_id, essay_rubrics)

            if not rubric:
                logger.warning("No rubric found for question %s", q_id)
                continue

            if htr_q.get("is_empty", True):
                # Empty answer — 0 marks
                q_result = self._zero_result(q_id, rubric)
            else:
                q_result = self._evaluate_question(q_id, student_answer, rubric)

            question_results.append(q_result)
            total_score += q_result["score"]
            total_max += q_result["max_score"]
            confidences.append(q_result["confidence"])

        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

        return EngineResult(
            engine_name=self.engine_name,
            status="success",
            confidence=round(avg_confidence, 4),
            data={
                "questions": question_results,
                "total_questions_evaluated": len(question_results),
                "total_essay_score": total_score,
                "total_essay_max": total_max,
            },
            provider_used=self._model_name,
        )

    def _evaluate_question(self, question_id: int, student_answer: str, rubric: dict) -> dict:
        """
        Evaluate a single essay question using the LLM.

        Builds the prompt, calls the LLM, parses the JSON response.
        """
        question_text = rubric.get("question_text", "")
        reference_answer = rubric.get("reference_answer", "")
        criteria = rubric.get("criteria", [])
        max_score = float(rubric.get("max_score", 0))

        # Build rubric string
        rubric_str = "\n".join([
            f"- {c['name']}: {c.get('description', '')} ({c['points']} points)"
            for c in criteria
        ])

        # Build the prompt
        user_prompt = JUDGE_USER_PROMPT_TEMPLATE.format(
            question_text=question_text,
            reference_answer=reference_answer,
            rubric_criteria=rubric_str,
            student_answer=student_answer,
        )

        full_prompt = JUDGE_SYSTEM_PROMPT + "\n\n" + user_prompt

        # Call LLM
        start_time = time.time()
        try:
            llm_response = self._call_llm(user_prompt)
            elapsed = (time.time() - start_time) * 1000
        except Exception as e:
            logger.error("LLM call failed: %s", str(e))
            return {
                "question_id": question_id,
                "score": 0,
                "max_score": max_score,
                "criteria_scores": {},
                "reasoning": f"LLM error: {str(e)}",
                "confidence": 0.0,
                "prompt_sent": full_prompt,
                "raw_llm_response": "",
                "model_used": self._model_name,
                "processing_time_ms": (time.time() - start_time) * 1000,
            }

        # Parse JSON response
        parsed = self._parse_llm_response(llm_response)
        elapsed = (time.time() - start_time) * 1000

        # Extract scores
        criterion_scores = parsed.get("scores", {})
        total = float(parsed.get("total", sum(criterion_scores.values())))
        reasoning = parsed.get("reasoning", "")

        # Cap at max score
        total = min(total, max_score)

        # Confidence based on how well-formed the response was
        confidence = self._calculate_judge_confidence(
            criterion_scores, criteria, parsed
        )

        return {
            "question_id": question_id,
            "score": total,
            "max_score": max_score,
            "criteria_scores": criterion_scores,
            "reasoning": reasoning,
            "question_text": question_text,
            "reference_answer": reference_answer,
            "student_answer": student_answer,
            "rubric_used": criteria,
            "confidence": round(confidence, 4),
            "prompt_sent": full_prompt,
            "raw_llm_response": llm_response,
            "model_used": self._model_name,
            "processing_time_ms": round(elapsed, 2),
        }

    def _call_llm(self, user_prompt: str) -> str:
        """
        Call the LLM via OpenAI-compatible API.
        Works with: vLLM, llama.cpp server, Ollama, LM Studio, etc.
        """
        payload = {
            "model": self._model_name,
            "messages": [
                {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self._temperature,
            "max_tokens": self._max_tokens,
            "response_format": {"type": "json_object"},
        }

        response = requests.post(
            self._api_url,
            json=payload,
            timeout=60,
            headers={"Content-Type": "application/json"},
        )
        response.raise_for_status()

        data = response.json()
        return data["choices"][0]["message"]["content"]

    def _parse_llm_response(self, response_text: str) -> dict:
        """
        Parse the LLM's JSON response.
        Handles common issues like markdown code blocks.
        """
        text = response_text.strip()

        # Remove markdown code blocks if present
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Try to extract JSON from the response
            import re
            match = re.search(r'\{[^{}]*\}', text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    pass

        logger.warning("Failed to parse LLM response as JSON: %s", text[:200])
        return {"scores": {}, "total": 0, "reasoning": f"Parse error: {text[:200]}"}

    def _calculate_judge_confidence(
        self, criterion_scores: dict, criteria: list, parsed: dict
    ) -> float:
        """
        Calculate confidence in the LLM's grading.

        Based on:
        - Did the LLM return all expected criteria?
        - Are scores within valid ranges?
        - Did it provide reasoning?
        """
        if not criteria:
            return 0.5

        score = 0.0
        total = 0.0

        # Check all criteria present (40%)
        total += 0.4
        expected_names = {c["name"] for c in criteria}
        found_names = set(criterion_scores.keys())
        if expected_names and found_names:
            overlap = len(expected_names & found_names) / len(expected_names)
            score += 0.4 * overlap

        # Check scores in valid range (30%)
        total += 0.3
        valid_scores = 0
        for c in criteria:
            c_name = c["name"]
            c_max = float(c.get("points", 0))
            if c_name in criterion_scores:
                c_score = float(criterion_scores[c_name])
                if 0 <= c_score <= c_max:
                    valid_scores += 1
        if criteria:
            score += 0.3 * (valid_scores / len(criteria))

        # Check reasoning present (30%)
        total += 0.3
        reasoning = parsed.get("reasoning", "")
        if len(reasoning) > 20:
            score += 0.3

        return score / total if total > 0 else 0.0

    def _find_rubric(self, question_id: int, rubrics: list) -> dict:
        """Find the rubric matching a question ID."""
        for r in rubrics:
            if r.get("question_number") == question_id or r.get("question_id") == question_id:
                return r
        # Fallback: match by index
        idx = question_id - 1
        if 0 <= idx < len(rubrics):
            return rubrics[idx]
        return None

    def _zero_result(self, question_id: int, rubric: dict) -> dict:
        """Return zero-score result for empty answers."""
        criteria = rubric.get("criteria", [])
        return {
            "question_id": question_id,
            "score": 0,
            "max_score": float(rubric.get("max_score", 0)),
            "criteria_scores": {c["name"]: 0 for c in criteria},
            "reasoning": "الطالب لم يكتب إجابة",
            "confidence": 1.0,
            "prompt_sent": "",
            "raw_llm_response": "",
            "model_used": self._model_name,
            "processing_time_ms": 0,
        }
