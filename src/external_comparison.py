"""Compatibility entry point for src.external_comparison."""
import sys

from src.backend.validation import external_comparison as implementation

sys.modules[__name__] = implementation
