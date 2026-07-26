from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = "academics"
router = DefaultRouter()
router.register("departments", views.DepartmentViewSet)
router.register("courses", views.CourseViewSet)
router.register("students", views.StudentViewSet)
router.register("exams", views.ExamViewSet)

urlpatterns = [
    path("", include(router.urls)),
]
