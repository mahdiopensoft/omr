from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api import ExamTemplateViewSet

app_name = "templates_engine"
router = DefaultRouter()
router.register("", ExamTemplateViewSet)

urlpatterns = [
    path("", include(router.urls)),
]
