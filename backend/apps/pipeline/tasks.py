"""
Pipeline Celery tasks — async paper processing.
"""

from celery import shared_task
import logging

logger = logging.getLogger("apps.pipeline")


@shared_task(bind=True, max_retries=2, default_retry_delay=60)
def process_paper_task(self, submission_id: str, provider_overrides: dict = None):
    """
    Process a single paper through the grading pipeline.
    Runs asynchronously via Celery.
    """
    from apps.submissions.models import Submission
    from .orchestrator import PipelineOrchestrator

    try:
        submission = Submission.objects.select_related("exam", "exam__template", "exam__answer_key").get(id=submission_id)
    except Submission.DoesNotExist:
        logger.error("Submission %s not found", submission_id)
        return {"error": f"Submission {submission_id} not found"}

    orchestrator = PipelineOrchestrator(provider_overrides=provider_overrides)
    result = orchestrator.run(submission)

    return {
        "submission_id": submission_id,
        "status": result["status"],
        "total_time_ms": result["total_time_ms"],
    }


@shared_task(bind=True)
def process_batch_task(self, batch_id: str, provider_overrides: dict = None):
    """
    Process all papers in a batch.
    Dispatches individual paper tasks to Celery workers.
    """
    from apps.submissions.models import SubmissionBatch

    try:
        batch = SubmissionBatch.objects.get(id=batch_id)
    except SubmissionBatch.DoesNotExist:
        logger.error("Batch %s not found", batch_id)
        return {"error": f"Batch {batch_id} not found"}

    batch.status = "processing"
    batch.save(update_fields=["status", "updated_at"])

    submissions = batch.submissions.filter(status="pending")
    batch.total_papers = submissions.count()
    batch.save(update_fields=["total_papers", "updated_at"])

    for submission in submissions:
        process_paper_task.delay(str(submission.id), provider_overrides)

    logger.info("Batch %s dispatched %d papers", batch_id, batch.total_papers)

    return {
        "batch_id": batch_id,
        "papers_dispatched": batch.total_papers,
    }
