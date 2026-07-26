"""
Accounts models — Custom User with role-based access.
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models

from core.mixins import UUIDPrimaryKeyMixin, TimestampMixin


class UserManager(BaseUserManager):
    """Custom manager for email-based authentication."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.Role.ADMIN)
        return self.create_user(email, password, **extra_fields)


class User(UUIDPrimaryKeyMixin, TimestampMixin, AbstractUser):
    """
    Custom User model — email-based authentication with roles.

    Roles:
      - ADMIN: Full system access
      - TEACHER: Create exams, view results
      - REVIEWER: Review flagged papers
      - VIEWER: Read-only access to results
    """

    class Role(models.TextChoices):
        ADMIN = "admin", "مدير النظام"
        TEACHER = "teacher", "أستاذ"
        REVIEWER = "reviewer", "مراجع"
        VIEWER = "viewer", "مشاهد"

    # Override username to use email
    username = None
    email = models.EmailField(unique=True, db_index=True)
    full_name = models.CharField(max_length=255)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.VIEWER)
    department = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    objects = UserManager()

    class Meta:
        db_table = "users"
        verbose_name = "مستخدم"
        verbose_name_plural = "المستخدمون"

    def __str__(self):
        return f"{self.full_name} ({self.email})"

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN

    @property
    def is_teacher(self):
        return self.role == self.Role.TEACHER

    @property
    def is_reviewer(self):
        return self.role == self.Role.REVIEWER
