"""
Provider Pattern Registry — enables swapping engine implementations at runtime.

Each engine (OMR, HTR, Judge, etc.) can have multiple providers:
  OMREngine → OpenCVOMR | YOLOOMR | FutureOMR
  HTREngine → TrOCR | HATFormer | QwenVL
  JudgeEngine → QwenJudge | LlamaJudge

Providers are registered globally and selected via settings or per-request.
"""

import logging
from typing import Dict, Type, Optional

from .base_engine import BaseEngine

logger = logging.getLogger("core.providers")


class ProviderRegistry:
    """
    Global registry for engine providers.

    Usage:
        # Register a provider
        registry.register("omr", "opencv", OpenCVOMREngine)
        registry.register("omr", "yolo", YOLOOMREngine)

        # Get a provider instance
        engine = registry.get("omr", "opencv")
        result = engine.process(image)

        # List available providers
        providers = registry.list_providers("omr")
        # → ["opencv", "yolo"]
    """

    def __init__(self):
        self._providers: Dict[str, Dict[str, Type[BaseEngine]]] = {}
        self._provider_kwargs: Dict[str, Dict[str, dict]] = {}  # default kwargs per provider
        self._instances: Dict[str, Dict[str, BaseEngine]] = {}

    def register(
        self,
        engine_type: str,
        provider_name: str,
        provider_class: Type[BaseEngine],
        default_kwargs: Optional[dict] = None,
    ):
        """
        Register a provider class for an engine type.

        Args:
            engine_type: Engine category (e.g., "omr", "htr", "judge")
            provider_name: Provider identifier (e.g., "opencv", "trocr")
            provider_class: Class that inherits from BaseEngine
            default_kwargs: Optional default constructor kwargs
        """
        if engine_type not in self._providers:
            self._providers[engine_type] = {}
            self._provider_kwargs[engine_type] = {}

        self._providers[engine_type][provider_name] = provider_class
        self._provider_kwargs[engine_type][provider_name] = default_kwargs or {}
        logger.info(
            "Registered provider: %s.%s → %s",
            engine_type, provider_name, provider_class.__name__
        )

    def get(self, engine_type: str, provider_name: Optional[str] = None) -> BaseEngine:
        """
        Get a provider instance (singleton per provider).

        Args:
            engine_type: Engine category
            provider_name: Specific provider. If None, uses the first registered.

        Returns:
            BaseEngine instance

        Raises:
            KeyError: If engine_type or provider_name not found
        """
        if engine_type not in self._providers:
            raise KeyError(f"No providers registered for engine type: {engine_type}")

        available = self._providers[engine_type]

        if provider_name is None:
            provider_name = next(iter(available))
        elif provider_name not in available:
            raise KeyError(
                f"Provider '{provider_name}' not found for '{engine_type}'. "
                f"Available: {list(available.keys())}"
            )

        # Lazy singleton instantiation
        if engine_type not in self._instances:
            self._instances[engine_type] = {}

        if provider_name not in self._instances[engine_type]:
            kwargs = self._provider_kwargs.get(engine_type, {}).get(provider_name, {})
            self._instances[engine_type][provider_name] = available[provider_name](**kwargs)
            logger.info("Instantiated provider: %s.%s", engine_type, provider_name)

        return self._instances[engine_type][provider_name]

    def list_providers(self, engine_type: str) -> list:
        """List all registered provider names for an engine type."""
        return list(self._providers.get(engine_type, {}).keys())

    def list_engine_types(self) -> list:
        """List all registered engine types."""
        return list(self._providers.keys())


# Global singleton registry
registry = ProviderRegistry()


def get_engine(engine_type: str, provider_name: Optional[str] = None) -> BaseEngine:
    """
    Convenience function to get an engine provider from the global registry.

    Usage:
        from core.providers import get_engine
        omr = get_engine("omr", "opencv")
        result = omr.process(image_data)
    """
    return registry.get(engine_type, provider_name)
