"""Compatibility entry point for src.web_body."""
import sys

from src.frontend import web_body as implementation

sys.modules[__name__] = implementation
