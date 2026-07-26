from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api import SubmissionViewSet, SubmissionBatchViewSet

app_name = "submissions"
router = DefaultRouter()
router.register("batches", SubmissionBatchViewSet)
router.register("papers", SubmissionViewSet)

urlpatterns = [
    path("", include(router.urls)),
]
