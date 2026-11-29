"""Compatibility entry point for src.knowledge_browser."""
import sys

from src.frontend import knowledge_browser as implementation

sys.modules[__name__] = implementation
