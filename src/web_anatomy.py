"""Compatibility entry point for src.web_anatomy."""
import sys

from src.backend.anatomy import web_anatomy as implementation

sys.modules[__name__] = implementation
