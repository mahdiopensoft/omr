"""
Main URL configuration for the Exam Grading System.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny


@api_view(["GET"])
@permission_classes([AllowAny])
def api_root(request):
    """API health check and root endpoint."""
    return Response({
        "name": "Exam Grading System API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "accounts": "/api/v1/accounts/",
            "academics": "/api/v1/academics/",
            "templates": "/api/v1/templates/",
            "submissions": "/api/v1/submissions/",
            "pipeline": "/api/v1/pipeline/",
            "review": "/api/v1/review/",
            "audit": "/api/v1/audit/",
        }
    })


urlpatterns = [
    # Admin
    path("admin/", admin.site.urls),

    # API Root
    path("api/v1/", api_root, name="api_root"),

    # API v1 endpoints
    path("api/v1/accounts/", include("apps.accounts.urls")),
    path("api/v1/academics/", include("apps.academics.urls")),
    path("api/v1/templates/", include("apps.templates_engine.urls")),
    path("api/v1/submissions/", include("apps.submissions.urls")),
    path("api/v1/omr/",         include("apps.omr.urls")),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
