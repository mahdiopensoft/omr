"""
config package — loads Celery app on Django startup.
"""
import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

from .celery import app as celery_app

__all__ = ("celery_app",)
