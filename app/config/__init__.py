"""Yapılandırma fabrikası."""
from __future__ import annotations

import os
from typing import Type

from .base import Config
from .development import DevelopmentConfig
from .production import ProductionConfig
from .testing import TestingConfig

_CONFIG_MAP: dict[str, Type[Config]] = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}


def get_config(name: str | None = None) -> Type[Config]:
    """FLASK_ENV veya argüman ile config sınıfı döner."""
    env = name or os.getenv("FLASK_ENV", "development")
    return _CONFIG_MAP.get(env, DevelopmentConfig)


__all__ = [
    "Config",
    "DevelopmentConfig",
    "TestingConfig",
    "ProductionConfig",
    "get_config",
]
