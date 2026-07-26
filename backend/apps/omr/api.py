"""
apps/omr/api.py — OMR API Endpoints
=====================================
POST /api/omr/grade/          رفع ورقة + تصحيح فوري (demo أو حقيقي)
GET  /api/omr/results/<id>/   عرض نتيجة محفوظة
GET  /api/omr/annotated/<id>/ صورة الورقة المُعلَّقة (PNG)
"""

import base64
import json
import logging
import os
import tempfile
import uuid

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework import permissions, status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

logger = logging.getLogger("apps.omr.api")

# مخزن مؤقت للنتائج (demo mode — لا قاعدة بيانات)
_RESULT_CACHE: dict = {}


@csrf_exempt
@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@permission_classes([permissions.AllowAny])
def grade_sheet(request):
    """
    رفع ورقة OMR وتصحيحها.

    Form-data:
        sheet_image  (file)    — صورة الورقة (PNG/JPG)
        answer_key   (str, optional) — JSON: {"1":"A","2":"C",...}
        dpi          (int, optional) — دقة الصورة (default: 300)
        save         (bool, optional) — حفظ في قاعدة البيانات

    Returns:
        {
            result_id, score, total_correct, total_answered,
            total_empty, score_percent, processing_ms,
            questions: [{q, marked, correct, is_correct, mode, states}, ...]
        }
    """
    image_file = request.FILES.get("sheet_image")
    if not image_file:
        return Response({"error": "sheet_image مطلوب"}, status=status.HTTP_400_BAD_REQUEST)

    # تحليل مفتاح الإجابات
    answer_key = {}
    raw_key = request.data.get("answer_key", "")
    if raw_key:
        try:
            parsed = json.loads(raw_key)
            # تحويل المفاتيح لأرقام
            answer_key = {int(k): v for k, v in parsed.items()}
        except (json.JSONDecodeError, ValueError) as e:
            return Response({"error": f"answer_key غير صحيح: {e}"}, status=status.HTTP_400_BAD_REQUEST)

    dpi = int(request.data.get("dpi", 300))

    # حفظ الصورة مؤقتاً
    suffix = os.path.splitext(image_file.name)[1] or ".png"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        for chunk in image_file.chunks():
            tmp.write(chunk)
        tmp_path = tmp.name

    try:
        from apps.omr.providers.svg_omr_engine import grade_sheet as _grade
        result = _grade(
            image_path=tmp_path,
            answer_key=answer_key if answer_key else None,
            dpi=dpi,
            use_ai=True,
        )
    except Exception as e:
        logger.exception("خطأ في التصحيح")
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    finally:
        os.unlink(tmp_path)

    # تحويل الصورة المُعلَّقة إلى base64
    annotated_b64 = base64.b64encode(result.pop("annotated_image")).decode()

    # توليد معرّف النتيجة وتخزينها
    result_id = str(uuid.uuid4())
    _RESULT_CACHE[result_id] = {
        "meta": {k: v for k, v in result.items() if k != "questions"},
        "questions": result["questions"],
        "annotated_b64": annotated_b64,
    }

    return Response({
        "result_id":       result_id,
        "score":           result["score"],
        "max_score":       result["max_score"],
        "score_percent":   result["score_percent"],
        "total_correct":   result["total_correct"],
        "total_wrong":     result["total_wrong"],
        "total_answered":  result["total_answered"],
        "total_empty":     result["total_empty"],
        "ai_corrections":  result["ai_corrections"],
        "processing_ms":   result["processing_ms"],
        "questions":       result["questions"],
        "annotated_image": annotated_b64,
    }, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def get_result(request, result_id: str):
    """عرض نتيجة محفوظة في الكاش."""
    cached = _RESULT_CACHE.get(result_id)
    if not cached:
        return Response({"error": "النتيجة غير موجودة أو انتهت صلاحيتها"}, status=status.HTTP_404_NOT_FOUND)
    return Response(cached)


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def get_annotated_image(request, result_id: str):
    """إرجاع الصورة المُعلَّقة كـ PNG مباشرة."""
    cached = _RESULT_CACHE.get(result_id)
    if not cached:
        return HttpResponse(status=404)
    img_bytes = base64.b64decode(cached["annotated_b64"])
    return HttpResponse(img_bytes, content_type="image/png")
