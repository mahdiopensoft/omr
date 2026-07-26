"""
Document Restoration App — معالجة الصورة الخام قبل المحاذاة.

هذا أول شيء يحدث بعد استلام الصورة الممسوحة.
الهدف: تحويل صورة ماسح ضوئي رديئة إلى صورة نظيفة جاهزة للمحاذاة.

الفرق بين Restoration و HTR Preprocessing:
  - Restoration: الصفحة كاملة، قبل Alignment
  - HTR Preprocessing: منطقة مقطوعة، بعد Alignment وقبل Recognition
"""
default_app_config = "apps.restoration.apps.RestorationConfig"
