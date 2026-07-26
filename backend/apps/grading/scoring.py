"""
Scoring Engine using Polars for high-performance vectorized grading.
Handles the bulk grading of OMR results against the answer key.
"""

import logging
try:
    import polars as pl
except ImportError:
    pl = None

from typing import List, Dict

logger = logging.getLogger("apps.grading")

class FastScoringEngine:
    """
    High-performance scoring engine that uses Polars to vector-match
    thousands of student answers against the answer key instantly.
    """
    
    @staticmethod
    def grade_batch(student_answers: List[Dict], answer_key: Dict[str, str], marks_per_q: float = 1.0):
        """
        Grades a batch of submissions.
        
        Args:
            student_answers: List of dicts e.g., [{"student_id": "123", "q1": "A", "q2": "B"}, ...]
            answer_key: Dict mapping question ID to correct answer, e.g., {"q1": "A", "q2": "C"}
            marks_per_q: Marks awarded for each correct answer.
            
        Returns:
            Polars DataFrame with calculated scores per student.
        """
        if pl is None:
            raise ImportError("Polars library is required for FastScoringEngine. Run: pip install polars")
            
        if not student_answers or not answer_key:
            return pl.DataFrame()
            
        # 1. Convert inputs to Polars DataFrames
        df_students = pl.DataFrame(student_answers)
        
        # Assuming df_students has columns: student_id, q1, q2, q3...
        q_cols = [col for col in df_students.columns if col != "student_id"]
        
        # Unpivot (melt) the dataframe to: student_id, question_id, student_answer
        df_long = df_students.unpivot(index="student_id", on=q_cols, variable_name="question_id", value_name="student_answer")
        
        # Convert answer key to DataFrame: question_id, correct_answer
        df_key = pl.DataFrame({
            "question_id": list(answer_key.keys()),
            "correct_answer": list(answer_key.values())
        })
        
        # 2. Join and Compare
        df_graded = df_long.join(df_key, on="question_id", how="left")
        
        # 3. Calculate Score
        # If student_answer == correct_answer -> marks_per_q else 0
        df_scored = df_graded.with_columns(
            pl.when(pl.col("student_answer") == pl.col("correct_answer"))
            .then(marks_per_q)
            .otherwise(0.0)
            .alias("score")
        )
        
        # 4. Aggregate back to student level
        df_final = df_scored.group_by("student_id").agg(
            pl.sum("score").alias("total_mcq_score"),
            pl.count("score").alias("answered_count"),
            (pl.col("student_answer") == pl.col("correct_answer")).sum().alias("correct_count")
        )
        
        return df_final
