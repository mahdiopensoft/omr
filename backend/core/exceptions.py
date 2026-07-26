"""
Custom exceptions for the Exam Grading System.

Structured error handling with DRF-compatible exception handler.
"""

from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


# ---------------------------------------------------------------------------
# Base Exceptions
# ---------------------------------------------------------------------------

class SystemPlatformError(Exception):
    """Base exception for all system errors."""
    default_message = "An unexpected error occurred."
    default_code = "system_error"

    def __init__(self, message=None, code=None, details=None):
        self.message = message or self.default_message
        self.code = code or self.default_code
        self.details = details or {}
        super().__init__(self.message)


# ---------------------------------------------------------------------------
# Engine Exceptions
# ---------------------------------------------------------------------------

class EngineError(SystemPlatformError):
    """Base exception for engine processing errors."""
    default_message = "Engine processing failed."
    default_code = "engine_error"


class AlignmentError(EngineError):
    """Raised when paper alignment fails (e.g., fiducials not found)."""
    default_message = "Paper alignment failed. Fiducial marks not detected."
    default_code = "alignment_failed"


class OMRError(EngineError):
    """Raised when OMR bubble detection fails."""
    default_message = "OMR processing failed."
    default_code = "omr_failed"


class HTRError(EngineError):
    """Raised when handwriting recognition fails."""
    default_message = "Handwriting text recognition failed."
    default_code = "htr_failed"


class JudgeError(EngineError):
    """Raised when LLM grading fails."""
    default_message = "LLM Judge evaluation failed."
    default_code = "judge_failed"


# ---------------------------------------------------------------------------
# Template Exceptions
# ---------------------------------------------------------------------------

class TemplateError(SystemPlatformError):
    """Base exception for template-related errors."""
    default_message = "Template operation failed."
    default_code = "template_error"


class TemplateNotFoundError(TemplateError):
    """Raised when a referenced template does not exist."""
    default_message = "Template not found."
    default_code = "template_not_found"


class TemplateValidationError(TemplateError):
    """Raised when template validation fails (e.g., overlapping regions)."""
    default_message = "Template validation failed."
    default_code = "template_invalid"


# ---------------------------------------------------------------------------
# Submission Exceptions
# ---------------------------------------------------------------------------

class SubmissionError(SystemPlatformError):
    """Base exception for submission-related errors."""
    default_message = "Submission processing failed."
    default_code = "submission_error"


class BarcodeUnreadableError(SubmissionError):
    """Raised when the barcode on a scanned paper cannot be read."""
    default_message = "Barcode is unreadable. Manual identification required."
    default_code = "barcode_unreadable"


# ---------------------------------------------------------------------------
# Pipeline Exceptions
# ---------------------------------------------------------------------------

class PipelineError(SystemPlatformError):
    """Raised when the pipeline orchestrator encounters an error."""
    default_message = "Pipeline processing failed."
    default_code = "pipeline_error"


class PipelineTimeoutError(PipelineError):
    """Raised when processing exceeds the maximum allowed time."""
    default_message = "Processing exceeded the maximum time limit."
    default_code = "pipeline_timeout"


# ---------------------------------------------------------------------------
# DRF Exception Handler
# ---------------------------------------------------------------------------

def custom_exception_handler(exc, context):
    """
    Custom exception handler for Django REST Framework.
    Wraps all errors in a consistent JSON format.
    """
    # Let DRF handle its own exceptions first
    response = exception_handler(exc, context)

    if response is not None:
        response.data = {
            "success": False,
            "error": {
                "code": getattr(exc, "default_detail", "error") if hasattr(exc, "default_detail") else "api_error",
                "message": str(exc.detail) if hasattr(exc, "detail") else str(exc),
                "details": response.data,
            }
        }
        return response

    # Handle our custom exceptions
    if isinstance(exc, SystemPlatformError):
        return Response(
            {
                "success": False,
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    return None
