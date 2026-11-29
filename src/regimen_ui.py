"""Compatibility entry point for src.regimen_ui."""
import sys

from src.frontend import regimen_ui as implementation

sys.modules[__name__] = implementation
