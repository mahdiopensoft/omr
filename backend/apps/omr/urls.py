"""
apps/omr/urls.py — OMR URL patterns
"""
from django.urls import path
from . import api

urlpatterns = [
    path("grade/",              api.grade_sheet,        name="omr-grade"),
    path("results/<str:result_id>/",  api.get_result,   name="omr-result"),
    path("annotated/<str:result_id>/", api.get_annotated_image, name="omr-annotated"),
]
