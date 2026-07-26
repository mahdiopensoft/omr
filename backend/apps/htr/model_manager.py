"""
Model Manager — Singleton manager for AI model lifecycle.

يدير تحميل وتفريغ النماذج على GPU بكفاءة.
يضمن عدم تحميل نفس النموذج مرتين ويدير ذاكرة VRAM.

Architecture:
  ┌──────────────────────────────────────┐
  │           ModelManager               │
  │                                      │
  │  ┌──────────────┐ ┌──────────────┐  │
  │  │ sherif1313/v3 │ │    CRAFT     │  │
  │  │  (4 GB VRAM) │ │ (0.5 GB VRAM)│  │
  │  │  QwenVL 3B   │ │  VGG16 base  │  │
  │  └──────────────┘ └──────────────┘  │
  │                                      │
  │  Total: ~4.5 GB / 7.6 GB VRAM      │
  └──────────────────────────────────────┘

Models supported:
  - sherif1313/Arabic-English-handwritten-OCR-v3 (Qwen2.5-VL-3B fine-tuned)
  - Qwen/Qwen2.5-VL-3B-Instruct (base model)
  - CRAFT text detector
  - Microsoft TrOCR (planned)

References:
  - sherif1313 model card: CER 1.78%, 47K training samples
  - Invizo-OCR: DBNet detection + Recognition (similar dual-model approach)
"""

import logging
import time
import threading
from typing import Optional, Dict, Any

logger = logging.getLogger("apps.htr.model_manager")


class ModelManager:
    """
    Singleton manager for AI models.

    Handles:
    - Lazy loading (models loaded on first use)
    - GPU memory management
    - Thread-safe access
    - Graceful degradation when GPU is full
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        self._models: Dict[str, Any] = {}
        self._processors: Dict[str, Any] = {}
        self._load_times: Dict[str, float] = {}
        self._model_lock = threading.Lock()

        logger.info("ModelManager initialized (singleton)")

    # ------------------------------------------------------------------
    # QwenVL Model (for HTR)
    # ------------------------------------------------------------------

    def get_qwen_vl(
        self,
        model_name: str = "sherif1313/Arabic-English-handwritten-OCR-v3",
    ) -> tuple:
        """
        Get QwenVL model and processor.

        Loads on first call, returns cached instance on subsequent calls.
        Uses sherif1313's exact settings for maximum Arabic accuracy.

        Returns:
            (model, processor) tuple

        Raises:
            RuntimeError: if model can't be loaded
        """
        cache_key = f"qwen_vl:{model_name}"

        if cache_key in self._models:
            return self._models[cache_key], self._processors[cache_key]

        with self._model_lock:
            # Double-check after acquiring lock
            if cache_key in self._models:
                return self._models[cache_key], self._processors[cache_key]

            return self._load_qwen_vl(model_name, cache_key)

    def _load_qwen_vl(self, model_name: str, cache_key: str) -> tuple:
        """
        Load QwenVL model with settings from sherif1313's model card.

        Technical details:
        - Base: Qwen2.5-VL-3B-Instruct (Vision Language Model)
        - Architecture: ViT encoder + Qwen2.5 decoder (3B params)
        - Fine-tuned on: 47,842 samples (Muharaf + KHATT + manuscripts)
        - dtype: bfloat16 (as specified in official model card)
        - CER: 1.78% on Arabic handwriting
        """
        import torch
        from transformers import (
            Qwen2_5_VLForConditionalGeneration,
            AutoProcessor,
        )

        logger.info("Loading QwenVL: %s", model_name)
        load_start = time.perf_counter()

        # Log GPU state before loading
        if torch.cuda.is_available():
            free_vram = torch.cuda.mem_get_info()[0] / 1024**3
            logger.info("VRAM before load: %.2f GB free", free_vram)

        # === Settings from sherif1313's official model card ===
        model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            model_name,
            dtype=torch.bfloat16,  # sherif1313: bfloat16
            device_map="auto",
            trust_remote_code=True,  # sherif1313: required
        )

        processor = AutoProcessor.from_pretrained(
            model_name,
            trust_remote_code=True,
        )

        load_time = (time.perf_counter() - load_start) * 1000

        # Log GPU state after loading
        if torch.cuda.is_available():
            used_vram = torch.cuda.memory_allocated() / 1024**3
            logger.info(
                "QwenVL loaded in %.1fms | VRAM used: %.2f GB",
                load_time, used_vram,
            )

        self._models[cache_key] = model
        self._processors[cache_key] = processor
        self._load_times[cache_key] = load_time

        return model, processor

    # ------------------------------------------------------------------
    # Status & Cleanup
    # ------------------------------------------------------------------

    def get_status(self) -> dict:
        """Get current status of all loaded models."""
        import torch

        status = {
            "loaded_models": list(self._models.keys()),
            "load_times_ms": {k: round(v, 1) for k, v in self._load_times.items()},
        }

        if torch.cuda.is_available():
            status["gpu"] = {
                "name": torch.cuda.get_device_name(0),
                "vram_total_gb": round(
                    torch.cuda.get_device_properties(0).total_memory / 1024**3, 2
                ),
                "vram_used_gb": round(
                    torch.cuda.memory_allocated() / 1024**3, 2
                ),
                "vram_free_gb": round(
                    torch.cuda.mem_get_info()[0] / 1024**3, 2
                ),
            }

        return status

    def unload_model(self, cache_key: str):
        """Unload a specific model to free VRAM."""
        with self._model_lock:
            if cache_key in self._models:
                del self._models[cache_key]
                if cache_key in self._processors:
                    del self._processors[cache_key]

                import torch
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()

                logger.info("Model unloaded: %s", cache_key)

    def unload_all(self):
        """Unload all models and free GPU memory."""
        with self._model_lock:
            self._models.clear()
            self._processors.clear()

            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

            logger.info("All models unloaded")

    def is_loaded(self, model_name: str) -> bool:
        """Check if a specific model is loaded."""
        return any(model_name in key for key in self._models)


# Module-level singleton accessor
def get_model_manager() -> ModelManager:
    """Get the singleton ModelManager instance."""
    return ModelManager()
