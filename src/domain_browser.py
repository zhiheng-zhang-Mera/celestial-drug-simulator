"""Compatibility entry point for src.domain_browser."""
import sys

from src.frontend import domain_browser as implementation

sys.modules[__name__] = implementation
