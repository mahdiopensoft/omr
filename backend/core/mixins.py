"""
Shared mixins for Django models used across apps.
"""

import uuid
from django.db import models


class UUIDPrimaryKeyMixin(models.Model):
    """Uses UUID as primary key instead of auto-incrementing integer."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimestampMixin(models.Model):
    """Adds created_at and updated_at timestamps."""
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SoftDeleteMixin(models.Model):
    """Soft delete support — marks records as deleted instead of removing them."""
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def soft_delete(self):
        from django.utils import timezone
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])


class BaseModel(UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Base model for all project models.
    Provides UUID PK + timestamps.
    """

    class Meta:
        abstract = True
        ordering = ["-created_at"]
